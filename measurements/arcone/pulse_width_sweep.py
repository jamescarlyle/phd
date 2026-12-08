import argparse
import csv
from datetime import datetime, timezone

import matplotlib.pyplot as plt
import numpy as np

from switching_probability import (
    configure_read,
    find_port,
    pulse_and_read_one,
    reassert_read_mode,
    read_single_cell,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Measure volatile threshold-switching probability versus "
            "pulse width for one ArC ONE memristor cell."
        )
    )

    parser.add_argument(
        "--port",
        default=None,
        help="Serial port (defaults to first /dev/cu.usbmodem*)",
    )
    parser.add_argument(
        "--word",
        type=int,
        default=5,
        help="Wordline index (default: 5)",
    )
    parser.add_argument(
        "--bit",
        type=int,
        default=5,
        help="Bitline index (default: 5)",
    )
    parser.add_argument(
        "--voltage",
        type=float,
        default=1.375,
        help="Fixed pulse voltage in volts (default: 1.375 V)",
    )
    parser.add_argument(
        "--pw-us",
        nargs="+",
        type=float,
        default=[1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0],
        help=(
            "Pulse widths in microseconds, for example: "
            "--pw-us 1 2 5 10 20 50 100"
        ),
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=30,
        help=(
            "Number of independent single-pulse trials at each width "
            "(default: 30)"
        ),
    )
    parser.add_argument(
        "--recovery-s",
        type=float,
        default=2.0,
        help=(
            "Recovery wait between pulse trials in seconds "
            "(default: 2.0 s)"
        ),
    )
    parser.add_argument(
        "--r-fire",
        type=float,
        default=5.0e5,
        help=(
            "Strong fired/LRS resistance threshold in ohms "
            "(default: 500 kOhm)"
        ),
    )
    parser.add_argument(
        "--r-event",
        type=float,
        default=9.0e5,
        help=(
            "Any-event resistance threshold in ohms "
            "(default: 900 kOhm)"
        ),
    )
    parser.add_argument(
        "--vread",
        type=float,
        default=0.2,
        help="Read voltage in volts (default: 0.2 V)",
    )
    parser.add_argument(
        "--readmode",
        type=int,
        default=2,
        help="Read mode: 0=Classic, 1=TIA, 2=TIA4P (default: 2)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=3.0,
        help="Per-operation timeout in seconds (default: 3.0)",
    )
    parser.add_argument(
        "--csv",
        default="pulse_width_sweep.csv",
        help="Raw trial CSV output path",
    )
    parser.add_argument(
        "--summary-csv",
        default="pulse_width_sweep_summary.csv",
        help="Per-width summary CSV output path",
    )
    parser.add_argument(
        "--plot",
        default="pulse_width_sweep.png",
        help="Switching probability plot output path",
    )

    args = parser.parse_args()

    if args.trials < 1:
        raise SystemExit("--trials must be at least 1.")

    if args.r_event < args.r_fire:
        raise SystemExit(
            "--r-event must be greater than or equal to --r-fire."
        )

    pulse_widths_us = sorted(set(args.pw_us))

    if not pulse_widths_us:
        raise SystemExit("No pulse widths specified.")

    port = find_port(args.port)

    raw_rows: list[dict[str, object]] = []
    summary_rows: list[dict[str, object]] = []

    arc = instrument.ArC1(port) if False else None

    from arc1pyqt import instrument

    arc = instrument.ArC1(port)

    try:
        fw = configure_read(
            arc,
            vread=args.vread,
            readmode=args.readmode,
        )

        print(
            f"[FW {fw[0]}.{fw[1]}] Connected on {port} | "
            f"Target W={args.word}, B={args.bit}"
        )
        print(
            f"Fixed voltage: {args.voltage:.6g} V | "
            f"Strong-fire threshold: {args.r_fire:.6g} Ohm | "
            f"Any-event threshold: {args.r_event:.6g} Ohm | "
            f"Trials per width: {args.trials}"
        )

        for pulse_width_us in pulse_widths_us:
            pw_s = pulse_width_us * 1e-6

            strong_fire_count = 0
            any_event_count = 0
            resistances: list[float] = []

            print(
                f"\nSweeping {args.voltage:.6g} V, "
                f"{pulse_width_us:.6g} us, "
                f"{args.trials} trials"
            )

            for trial in range(1, args.trials + 1):
                resistance = pulse_and_read_one(
                    arc,
                    word=args.word,
                    bit=args.bit,
                    voltage=float(args.voltage),
                    pw_s=pw_s,
                    timeout_s=args.timeout,
                )

                strong_fire = resistance < args.r_fire
                any_event = resistance < args.r_event

                resistances.append(resistance)

                if strong_fire:
                    strong_fire_count += 1

                if any_event:
                    any_event_count += 1

                timestamp = datetime.now(timezone.utc).isoformat()

                if strong_fire:
                    classification = "STRONG_FIRE"
                elif any_event:
                    classification = "PARTIAL_EVENT"
                else:
                    classification = "NO_EVENT"

                print(
                    f"  Trial {trial:02d}/{args.trials} "
                    f"({args.voltage:.6g} V, "
                    f"{pulse_width_us:.6g} us) -> "
                    f"{resistance:.6g} Ohm | "
                    f"{classification}"
                )

                raw_rows.append(
                    {
                        "timestamp_utc": timestamp,
                        "word": args.word,
                        "bit": args.bit,
                        "voltage_v": float(args.voltage),
                        "pulse_width_us": pulse_width_us,
                        "pulse_width_s": pw_s,
                        "trial": trial,
                        "readmode": args.readmode,
                        "resistance_ohm": resistance,
                        "strong_fired": int(strong_fire),
                        "any_event": int(any_event),
                        "classification": classification,
                        "strong_fire_threshold_ohm": args.r_fire,
                        "any_event_threshold_ohm": args.r_event,
                    }
                )

                if args.recovery_s > 0:
                    import time

                    time.sleep(args.recovery_s)

            strong_probability = strong_fire_count / args.trials
            any_probability = any_event_count / args.trials

            resistances_array = np.asarray(resistances, dtype=float)

            summary_rows.append(
                {
                    "voltage_v": float(args.voltage),
                    "pulse_width_us": pulse_width_us,
                    "pulse_width_s": pw_s,
                    "trials": args.trials,
                    "strong_fired_count": strong_fire_count,
                    "strong_fire_probability": strong_probability,
                    "any_event_count": any_event_count,
                    "any_event_probability": any_probability,
                    "strong_fire_threshold_ohm": args.r_fire,
                    "any_event_threshold_ohm": args.r_event,
                    "median_resistance_ohm": float(
                        np.median(resistances_array)
                    ),
                    "min_resistance_ohm": float(
                        np.min(resistances_array)
                    ),
                    "max_resistance_ohm": float(
                        np.max(resistances_array)
                    ),
                }
            )

            print(
                f"  Result: "
                f"{strong_fire_count}/{args.trials} strong fires | "
                f"P(strong fire) = {strong_probability:.3f} | "
                f"{any_event_count}/{args.trials} any events | "
                f"P(any event) = {any_probability:.3f}"
            )

    finally:
        arc.close()

    csv_fields = [
        "timestamp_utc",
        "word",
        "bit",
        "voltage_v",
        "pulse_width_us",
        "pulse_width_s",
        "trial",
        "readmode",
        "resistance_ohm",
        "strong_fired",
        "any_event",
        "classification",
        "strong_fire_threshold_ohm",
        "any_event_threshold_ohm",
    ]

    with open(args.csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(raw_rows)

    summary_fields = [
        "voltage_v",
        "pulse_width_us",
        "pulse_width_s",
        "trials",
        "strong_fired_count",
        "strong_fire_probability",
        "any_event_count",
        "any_event_probability",
        "strong_fire_threshold_ohm",
        "any_event_threshold_ohm",
        "median_resistance_ohm",
        "min_resistance_ohm",
        "max_resistance_ohm",
    ]

    with open(args.summary_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary_rows)

    widths = np.asarray(
        [row["pulse_width_us"] for row in summary_rows],
        dtype=float,
    )
    strong_probabilities = np.asarray(
        [row["strong_fire_probability"] for row in summary_rows],
        dtype=float,
    )
    any_probabilities = np.asarray(
        [row["any_event_probability"] for row in summary_rows],
        dtype=float,
    )

    fig, ax = plt.subplots(figsize=(7.5, 4.8))

    ax.plot(
        widths,
        strong_probabilities,
        marker="o",
        linewidth=1.5,
        markersize=5,
        label=f"Strong fire < {args.r_fire / 1e3:.0f} kOhm",
    )

    ax.plot(
        widths,
        any_probabilities,
        marker="s",
        linewidth=1.5,
        markersize=5,
        linestyle="--",
        label=f"Any event < {args.r_event / 1e3:.0f} kOhm",
    )

    ax.set_xscale("log")
    ax.set_xlabel("Pulse width (us)")
    ax.set_ylabel("Switching probability")
    ax.set_title(
        "SnO volatile threshold-switching probability\n"
        f"({args.voltage:.6g} V, "
        f"{args.trials} trials per width)"
    )
    ax.set_ylim(-0.05, 1.05)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()

    fig.tight_layout()
    fig.savefig(args.plot, dpi=200)

    print(f"\nSaved {len(raw_rows)} trial rows to {args.csv}")
    print(
        f"Saved {len(summary_rows)} summary rows to "
        f"{args.summary_csv}"
    )
    print(f"Saved plot to {args.plot}")


if __name__ == "__main__":
    main()
