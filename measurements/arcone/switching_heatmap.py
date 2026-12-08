import argparse
import csv
import math
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from arc1pyqt import instrument

from endurance import configure_read, find_port, pulse_and_read_one


RAW_FIELDS = [
    "timestamp_utc", "sequence", "word", "bit", "voltage_v",
    "pulse_width_us", "pulse_width_s", "trial", "readmode", "vread_v",
    "recovery_s", "operation_elapsed_s", "resistance_ohm", "valid",
    "response", "response_threshold_ohm",
]
SUMMARY_FIELDS = [
    "voltage_v", "pulse_width_us", "pulse_width_s", "trials_requested",
    "trials_attempted", "valid_trials", "invalid_trials", "responses",
    "response_probability", "median_resistance_ohm", "response_threshold_ohm",
]


def save_outputs(args, voltages, widths, results, partial):
    matrix = np.full((len(voltages), len(widths)), np.nan)
    labels = np.full(matrix.shape, "", dtype=object)
    with open(args.summary_csv, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        for i, voltage in enumerate(voltages):
            for j, width in enumerate(widths):
                rows = results[(voltage, width)]
                good = [row for row in rows if row["valid"]]
                n = len(good)
                count = sum(row["response"] for row in good)
                probability = count / n if n else None
                if n:
                    matrix[i, j] = probability
                    labels[i, j] = f"{probability:.2f}" # \n{count}/{n}
                writer.writerow({
                    "voltage_v": voltage,
                    "pulse_width_us": width,
                    "pulse_width_s": width * 1e-6,
                    "trials_requested": args.trials,
                    "trials_attempted": len(rows),
                    "valid_trials": n,
                    "invalid_trials": len(rows) - n,
                    "responses": count,
                    "response_probability": probability,
                    "median_resistance_ohm": float(np.median([
                        row["resistance_ohm"] for row in good
                    ])) if n else None,
                    "response_threshold_ohm": args.r_fire,
                })

    fig, ax = plt.subplots(
        figsize=(max(6, len(widths) * 1.1), max(4, len(voltages) * 0.7 + 2)),
        constrained_layout=True,
    )
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("lightgray")
    image = ax.imshow(
        np.ma.masked_invalid(matrix), origin="lower", aspect="auto",
        vmin=0, vmax=1, cmap=cmap, interpolation="nearest",
    )
    ax.set_xticks(range(len(widths)), [f"{w:g}" for w in widths])
    ax.set_yticks(range(len(voltages)), [f"{v:g}" for v in voltages])
    ax.set_xlabel("Pulse width (us)")
    ax.set_ylabel("Pulse voltage (V)")
    for (i, j), value in np.ndenumerate(matrix):
        ax.text(
            j, i, labels[i, j] if np.isfinite(value) else "not measured",
            ha="center", va="center", fontsize=9,
            color="black" if not np.isfinite(value) or value > 0.55 else "white",
        )
    status = "PARTIAL RUN" if partial else "completed"
    ax.set_title(
        f"Device word: {args.word} bit: {args.bit} Status: {status}\n"
        f"Returned R < {args.r_fire / 1000:g} kOhm | {args.order} order"
    )
    fig.colorbar(image, ax=ax, label="Response probability (responses / valid trials)")
    fig.savefig(args.plot, dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(
        description="Single voltage x pulse-width probability heatmap. "
                    "Imports the unchanged communication helpers from endurance.py."
    )
    parser.add_argument("--port", default=None)
    parser.add_argument("--word", type=int, default=5)
    parser.add_argument("--bit", type=int, default=5)
    parser.add_argument("--voltages", "--voltage", dest="voltages",
                        nargs="+", type=float, required=True)
    parser.add_argument("--pw-us", nargs="+", type=float, required=True)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--recovery-s", type=float, default=2.0)
    parser.add_argument("--r-fire", type=float, default=500000.0,
                        help="Response if returned resistance is below this value (Ohm)")
    parser.add_argument("--vread", type=float, default=0.2)
    parser.add_argument("--readmode", type=int, choices=[0, 1, 2], default=2)
    parser.add_argument("--timeout", type=float, default=3.0)
    parser.add_argument("--order", choices=["blocked", "randomized"], default="blocked")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--csv", default="switching_heatmap.csv")
    parser.add_argument("--summary-csv", default="switching_heatmap_summary.csv")
    parser.add_argument("--plot", default="switching_heatmap.png")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    numbers = args.voltages + args.pw_us + [
        args.recovery_s, args.r_fire, args.vread, args.timeout,
    ]
    if not all(math.isfinite(x) for x in numbers):
        parser.error("Numeric settings must be finite.")
    if args.trials < 1 or any(w <= 0 for w in args.pw_us):
        parser.error("Trials must be >= 1 and pulse widths must be positive.")
    if args.recovery_s < 0 or args.timeout <= 0 or args.r_fire <= 0:
        parser.error("Recovery must be >= 0; timeout and r-fire must be positive.")
    outputs = [Path(p).resolve() for p in (args.csv, args.summary_csv, args.plot)]
    if len(set(outputs)) != 3:
        parser.error("Output paths must differ.")
    if Path(__file__).resolve() in outputs or Path(__file__).with_name("endurance.py").resolve() in outputs:
        parser.error("Output paths must not overwrite either script.")
    if not args.overwrite and any(p.exists() for p in outputs):
        parser.error("Output exists; choose new names or pass --overwrite.")
    for p in outputs:
        p.parent.mkdir(parents=True, exist_ok=True)

    voltages = sorted(set(args.voltages))
    widths = sorted(set(args.pw_us))
    pairs = [(v, w) for v in voltages for w in widths]
    results = {pair: [] for pair in pairs}
    if args.order == "blocked":
        schedule = [(v, w, trial) for v, w in pairs
                    for trial in range(1, args.trials + 1)]
    else:
        schedule = []
        rng = random.Random(args.seed)
        for trial in range(1, args.trials + 1):
            shuffled = pairs.copy()
            rng.shuffle(shuffled)
            schedule.extend((v, w, trial) for v, w in shuffled)

    port = find_port(args.port)
    total = len(schedule)
    print(f"{len(voltages)} voltages x {len(widths)} widths x {args.trials} trials "
          f"= {total} programming pulses")
    print(f"Response: returned R < {args.r_fire:g} Ohm")
    print("One pulse-and-read operation per trial; no extra standalone reads.")
    print(f"Order: {args.order}; requested recovery wait: {args.recovery_s:g} s")
    arc = None
    failure = None
    try:
        with open(args.csv, "w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=RAW_FIELDS)
            writer.writeheader()
            handle.flush()
            arc = instrument.ArC1(port)
            fw = configure_read(arc, vread=args.vread, readmode=args.readmode)
            print(f"[FW {fw[0]}.{fw[1]}] Connected on {port} | "
                  f"Target W={args.word}, B={args.bit}")
            for sequence, (voltage, width, trial) in enumerate(schedule, 1):
                start = time.monotonic()
                resistance = float(pulse_and_read_one(
                    arc, word=args.word, bit=args.bit,
                    voltage=voltage, pw_s=width * 1e-6, timeout_s=args.timeout,
                ))
                elapsed = time.monotonic() - start
                valid = math.isfinite(resistance) and resistance > 0
                response = int(resistance < args.r_fire) if valid else ""
                row = {
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "sequence": sequence, "word": args.word, "bit": args.bit,
                    "voltage_v": voltage, "pulse_width_us": width,
                    "pulse_width_s": width * 1e-6, "trial": trial,
                    "readmode": args.readmode, "vread_v": args.vread,
                    "recovery_s": args.recovery_s, "operation_elapsed_s": elapsed,
                    "resistance_ohm": resistance, "valid": int(valid),
                    "response": response, "response_threshold_ohm": args.r_fire,
                }
                writer.writerow(row)
                handle.flush()
                results[(voltage, width)].append(row)
                state = "INVALID" if not valid else "RESPONSE" if response else "no response"
                print(f"[{sequence}/{total}] {voltage:g} V, {width:g} us | "
                      f"trial {trial}/{args.trials} -> {resistance:.6g} Ohm | {state}")
                if not valid:
                    raise RuntimeError("Invalid resistance; stopped without retry.")
                if sequence < total:
                    time.sleep(args.recovery_s)
    except (Exception, KeyboardInterrupt) as exc:
        failure = exc
    finally:
        if arc is not None:
            try:
                arc.close()
            except Exception as exc:
                print(f"Warning while closing connection: {exc}")

    save_outputs(args, voltages, widths, results, partial=failure is not None)
    print(f"Raw trials: {args.csv}")
    print(f"Summary: {args.summary_csv}")
    print(f"Heatmap: {args.plot}")
    if failure is not None:
        raise SystemExit(f"Acquisition stopped: {type(failure).__name__}: {failure}")


if __name__ == "__main__":
    main()
