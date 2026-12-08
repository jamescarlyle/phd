import argparse
import csv
import glob
import struct
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from arc1pyqt import instrument


def find_port(explicit_port: str | None) -> str:
    if explicit_port:
        return explicit_port

    ports = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not ports:
        raise RuntimeError(
            "No /dev/cu.usbmodem* port found. Check USB connection."
        )
    return ports[0]


def drain_bytes(arc: instrument.ArC1, wait_s: float = 0.25) -> bytes:
    deadline = time.monotonic() + wait_s
    out = bytearray()

    while time.monotonic() < deadline:
        n = arc.port.in_waiting
        if n:
            out.extend(arc.port.read(n))
        time.sleep(0.02)

    return bytes(out)


def read_float32_with_timeout(
    arc: instrument.ArC1,
    label: str,
    timeout_s: float = 3.0,
) -> float:
    deadline = time.monotonic() + timeout_s
    buf = bytearray()

    while len(buf) < 4 and time.monotonic() < deadline:
        avail = arc.port.in_waiting

        if avail > 0:
            buf.extend(arc.port.read(min(avail, 4 - len(buf))))

        if buf == b"1\n":
            buf.clear()
        elif buf.endswith(b"1\n") and len(buf) > 4:
            del buf[-2:]
        else:
            time.sleep(0.01)

    if len(buf) < 4:
        raise TimeoutError(
            f"Timed out after {timeout_s}s during {label}; "
            f"received {len(buf)} byte(s): {bytes(buf)!r}"
        )

    val = struct.unpack("<f", bytes(buf[:4]))[0]
    return val


def configure_read(
    arc: instrument.ArC1,
    vread: float,
    readmode: int,
    settle_s: float = 0.25,
) -> tuple[int, int]:
    arc.port.timeout = 2.0
    arc.port.write_timeout = 2.0
    time.sleep(settle_s)

    arc.port.reset_input_buffer()
    arc.port.reset_output_buffer()

    arc.port.write(b"999\n")
    arc.port.flush()

    fw_raw = drain_bytes(arc, wait_s=0.3)

    if len(fw_raw) < 4:
        raise ConnectionError(
            "No firmware response to 999\\n on "
            f"{arc.port.port}. "
            "If USB-CDC is wedged, unplug and replug the ArC ONE USB cable."
        )

    fw = struct.unpack("<2H", fw_raw[:4])

    read_mode_code = 3 if (vread < 0 and readmode == 2) else int(readmode)

    for cmd in [
        "01\n",
        f"{read_mode_code}\n",
        f"{float(vread):f}\n",
    ]:
        arc.write_b(cmd)
        arc.port.flush()
        drain_bytes(arc, wait_s=0.2)

    return fw


def pulse_and_read_one(
    arc: instrument.ArC1,
    word: int,
    bit: int,
    voltage: float,
    pw_s: float,
    timeout_s: float = 3.0,
) -> float:
    while arc.port.in_waiting:
        arc.port.read(arc.port.in_waiting)

    arc.write_b("3\n")
    arc.write_b(f"{int(word)}\n")
    arc.write_b(f"{int(bit)}\n")
    arc.write_b(f"{float(voltage):f}\n")
    arc.write_b(f"{float(pw_s):f}\n")
    arc.port.flush()

    return read_float32_with_timeout(
        arc,
        label=(
            f"pulseread_one(W={word}, B={bit}, "
            f"V={voltage}V, pw={pw_s}s)"
        ),
        timeout_s=timeout_s,
    )


def read_single_cell(
    arc: instrument.ArC1,
    word: int,
    bit: int,
    timeout_s: float = 3.0,
) -> float:
    while arc.port.in_waiting:
        arc.port.read(arc.port.in_waiting)

    arc.write_b("1\n")
    arc.write_b(f"{int(word)}\n")
    arc.write_b(f"{int(bit)}\n")
    arc.port.flush()

    return read_float32_with_timeout(
        arc,
        label=f"read_one(W={word}, B={bit})",
        timeout_s=timeout_s,
    )


def reassert_read_mode(
    arc: instrument.ArC1,
    vread: float,
    readmode: int,
) -> None:
    read_mode_code = 3 if (vread < 0 and readmode == 2) else int(readmode)

    for cmd in [
        "01\n",
        f"{read_mode_code}\n",
        f"{float(vread):f}\n",
    ]:
        arc.write_b(cmd)
        arc.port.flush()
        drain_bytes(arc, wait_s=0.15)


def parse_voltages(args: argparse.Namespace) -> list[float]:
    if args.voltages:
        return [float(value) for value in args.voltages]

    if args.vstart is None or args.vstop is None or args.vstep is None:
        raise SystemExit(
            "Specify either --voltages or all of "
            "--vstart, --vstop and --vstep."
        )

    if args.vstep <= 0:
        raise SystemExit("--vstep must be positive.")

    if args.vstop < args.vstart:
        raise SystemExit("--vstop must be greater than or equal to --vstart.")

    values = []
    value = args.vstart

    while value <= args.vstop + (args.vstep / 2.0):
        values.append(round(value, 6))
        value += args.vstep

    return values


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Measure volatile threshold-switching probability versus "
            "pulse voltage for one ArC ONE memristor cell."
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
        "--voltages",
        nargs="+",
        type=float,
        default=None,
        help=(
            "Explicit list of pulse voltages, for example: "
            "--voltages 1.40 1.45 1.50 1.55 1.60"
        ),
    )
    parser.add_argument(
        "--vstart",
        type=float,
        default=None,
        help="First pulse voltage in volts",
    )
    parser.add_argument(
        "--vstop",
        type=float,
        default=None,
        help="Last pulse voltage in volts",
    )
    parser.add_argument(
        "--vstep",
        type=float,
        default=None,
        help="Voltage step in volts",
    )

    parser.add_argument(
        "--trials",
        type=int,
        default=20,
        help=(
            "Number of independent single-pulse trials at each voltage "
            "(default: 20)"
        ),
    )
    parser.add_argument(
        "--pw-us",
        type=float,
        default=100.0,
        help="Pulse width in microseconds (default: 100 us)",
    )
    parser.add_argument(
        "--recovery-s",
        type=float,
        default=1.0,
        help=(
            "Recovery wait between pulse trials in seconds "
            "(default: 1.0 s)"
        ),
    )

    parser.add_argument(
        "--r-fire",
        type=float,
        default=5.0e5,
        help=(
            "Resistance threshold defining a fired/LRS event in ohms "
            "(default: 500 kOhm)"
        ),
    )

    parser.add_argument(
        "--reads",
        type=int,
        default=0,
        help=(
            "Number of post-pulse 0.2 V reads after each trial "
            "(default: 0). Set to a positive value to reproduce the "
            "original endurance.py read sequence."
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
        "--delay",
        type=float,
        default=0.0,
        help=(
            "Pause in seconds between consecutive post-pulse reads "
            "(default: 0.0)"
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=3.0,
        help="Per-operation timeout in seconds (default: 3.0)",
    )

    parser.add_argument(
        "--csv",
        default="switching_probability.csv",
        help="Raw trial CSV output path",
    )
    parser.add_argument(
        "--summary-csv",
        default="switching_probability_summary.csv",
        help="Per-voltage summary CSV output path",
    )
    parser.add_argument(
        "--plot",
        default="switching_probability.png",
        help="Switching probability plot output path",
    )

    args = parser.parse_args()

    if args.trials < 1:
        raise SystemExit("--trials must be at least 1.")

    if args.reads < 0:
        raise SystemExit("--reads must be zero or positive.")

    voltages = parse_voltages(args)

    if not voltages:
        raise SystemExit("No pulse voltages specified.")

    pw_s = args.pw_us * 1e-6
    port = find_port(args.port)

    raw_rows: list[dict[str, object]] = []
    summary_rows: list[dict[str, object]] = []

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
            f"Fire threshold: {args.r_fire:.6g} Ohm | "
            f"Trials per voltage: {args.trials} | "
            f"Post-pulse reads: {args.reads}"
        )

        for voltage in voltages:
            fired_count = 0
            resistances: list[float] = []

            print(
                f"\nSweeping {voltage:.6g} V, "
                f"{args.pw_us:.6g} us, "
                f"{args.trials} trials"
            )

            for trial in range(1, args.trials + 1):
                r_post_pulse = pulse_and_read_one(
                    arc,
                    word=args.word,
                    bit=args.bit,
                    voltage=float(voltage),
                    pw_s=pw_s,
                    timeout_s=args.timeout,
                )

                fired = r_post_pulse < args.r_fire
                resistances.append(r_post_pulse)

                if fired:
                    fired_count += 1

                timestamp = datetime.now(timezone.utc).isoformat()

                print(
                    f"Trial {trial:02d}/{args.trials} "
                    f"({voltage:.6g} V, {args.pw_us:.6g} us) -> "
                    f"{r_post_pulse:.6g} Ohm | "
                    f"{'FIRED' if fired else 'no fire'}"
                )

                raw_rows.append(
                    {
                        "timestamp_utc": timestamp,
                        "phase": "pulse",
                        "step": trial,
                        "word": args.word,
                        "bit": args.bit,
                        "voltage_v": float(voltage),
                        "pulse_width_s": pw_s,
                        "readmode": args.readmode,
                        "resistance_ohm": r_post_pulse,
                        "trial": trial,
                        "fired": int(fired),
                        "fire_threshold_ohm": args.r_fire,
                    }
                )

                if args.reads > 0:
                    reassert_read_mode(
                        arc,
                        vread=args.vread,
                        readmode=args.readmode,
                    )

                    for r_idx in range(1, args.reads + 1):
                        r_val = read_single_cell(
                            arc,
                            word=args.word,
                            bit=args.bit,
                            timeout_s=args.timeout,
                        )

                        read_timestamp = datetime.now(
                            timezone.utc
                        ).isoformat()

                        if (
                            r_idx == 1
                            or r_idx % 10 == 0
                            or r_idx == args.reads
                        ):
                            print(
                                f"  Read {r_idx}/{args.reads} "
                                f"({args.vread} V) -> "
                                f"{r_val:.6g} Ohm"
                            )

                        raw_rows.append(
                            {
                                "timestamp_utc": read_timestamp,
                                "phase": "read",
                                "step": r_idx,
                                "word": args.word,
                                "bit": args.bit,
                                "voltage_v": args.vread,
                                "pulse_width_s": 0.0,
                                "readmode": args.readmode,
                                "resistance_ohm": r_val,
                                "trial": trial,
                                "fired": int(fired),
                                "fire_threshold_ohm": args.r_fire,
                            }
                        )

                        if args.delay > 0 and r_idx < args.reads:
                            time.sleep(args.delay)

                if args.recovery_s > 0:
                    time.sleep(args.recovery_s)

            probability = fired_count / args.trials
            resistances_array = np.asarray(resistances, dtype=float)

            summary_rows.append(
                {
                    "voltage_v": float(voltage),
                    "pulse_width_s": pw_s,
                    "trials": args.trials,
                    "fired_count": fired_count,
                    "switching_probability": probability,
                    "fire_threshold_ohm": args.r_fire,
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
                f"  Result: {fired_count}/{args.trials} fired | "
                f"P(switch) = {probability:.3f}"
            )

    finally:
        arc.close()

    csv_fields = [
        "timestamp_utc",
        "phase",
        "step",
        "word",
        "bit",
        "voltage_v",
        "pulse_width_s",
        "readmode",
        "resistance_ohm",
        "trial",
        "fired",
        "fire_threshold_ohm",
    ]

    with open(args.csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(raw_rows)

    summary_fields = [
        "voltage_v",
        "pulse_width_s",
        "trials",
        "fired_count",
        "switching_probability",
        "fire_threshold_ohm",
        "median_resistance_ohm",
        "min_resistance_ohm",
        "max_resistance_ohm",
    ]

    with open(args.summary_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary_rows)

    voltages_array = np.asarray(
        [row["voltage_v"] for row in summary_rows],
        dtype=float,
    )
    probabilities = np.asarray(
        [row["switching_probability"] for row in summary_rows],
        dtype=float,
    )

    fig, ax = plt.subplots(figsize=(7.0, 4.5))

    ax.plot(
        voltages_array,
        probabilities,
        marker="o",
        linewidth=1.5,
        markersize=5,
    )

    ax.set_xlabel("Pulse voltage (V)")
    ax.set_ylabel("Switching probability")
    ax.set_title(
        "SnO volatile threshold-switching probability\n"
        f"({args.pw_us:.6g} us pulses, "
        f"{args.trials} trials per voltage)"
    )
    ax.set_ylim(-0.05, 1.05)
    ax.grid(True, which="both", alpha=0.3)

    fig.tight_layout()
    fig.savefig(args.plot, dpi=200)

    print(f"\nSaved {len(raw_rows)} rows to {args.csv}")
    print(
        f"Saved {len(summary_rows)} summary rows to "
        f"{args.summary_csv}"
    )
    print(f"Saved plot to {args.plot}")


if __name__ == "__main__":
    main()
