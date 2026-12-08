import argparse
import csv
import glob
import struct
import time
from datetime import datetime, timezone
import numpy as np
from arc1pyqt import instrument


def find_port(explicit_port: str | None) -> str:
    if explicit_port:
        return explicit_port
    ports = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not ports:
        raise RuntimeError("No /dev/cu.usbmodem* port found. Check USB connection.")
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


def read_float32_with_timeout(arc: instrument.ArC1, label: str, timeout_s: float = 3.0) -> float:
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
    return float(np.float32(val))


def configure_read(arc: instrument.ArC1, vread: float, readmode: int, settle_s: float = 0.3) -> tuple[int, int]:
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
            f"No firmware response to 999\\n on {arc.port.port}. "
            "If USB-CDC is wedged, unplug and replug the ArC ONE USB cable."
        )
    fw = struct.unpack("<2H", fw_raw[:4])

    read_mode_code = 3 if (vread < 0 and readmode == 2) else int(readmode)
    for cmd in ["01\n", f"{read_mode_code}\n", f"{float(vread):f}\n"]:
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
        label=f"pulseread_one(W={word}, B={bit}, V={voltage}V, pw={pw_s}s)",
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Pulse W5B5 twice at 1V, then run 100 reads at 0.2V.")
    parser.add_argument("--port", default=None, help="Serial port (defaults to first /dev/cu.usbmodem*)")
    parser.add_argument("--word", type=int, default=5, help="Wordline index (default: 5)")
    parser.add_argument("--bit", type=int, default=5, help="Bitline index (default: 5)")
    parser.add_argument("--pulses", type=int, default=2, help="Number of pulses before reads (default: 2)")
    parser.add_argument("--vpulse", type=float, default=1.0, help="Pulse voltage in volts (default: 1.0)")
    parser.add_argument("--pw-us", type=float, default=100.0, help="Pulse width in microseconds (default: 100 us)")
    parser.add_argument("--reads", type=int, default=100, help="Number of reads after pulsing (default: 100)")
    parser.add_argument("--vread", type=float, default=0.2, help="Read voltage in volts (default: 0.2)")
    parser.add_argument("--readmode", type=int, default=2, help="Read mode: 0=Classic, 1=TIA, 2=TIA4P (default: 2)")
    parser.add_argument("--delay", type=float, default=0.0, help="Pause in seconds between consecutive reads (default: 0.0)")
    parser.add_argument("--timeout", type=float, default=3.0, help="Per-operation timeout in seconds (default: 3.0)")
    parser.add_argument("--csv", default=None, help="Optional output CSV path")
    args = parser.parse_args()

    port = find_port(args.port)
    pw_s = args.pw_us * 1e-6
    rows: list[dict[str, object]] = []

    arc = instrument.ArC1(port)
    try:
        fw = configure_read(arc, vread=args.vread, readmode=args.readmode)
        print(f"[FW {fw[0]}.{fw[1]}] Connected on {port} | Target W={args.word}, B={args.bit}")

        for p_idx in range(1, args.pulses + 1):
            r_post_pulse = pulse_and_read_one(
                arc,
                word=args.word,
                bit=args.bit,
                voltage=args.vpulse,
                pw_s=pw_s,
                timeout_s=args.timeout,
            )
            ts = datetime.now(timezone.utc).isoformat()
            print(f"Pulse {p_idx}/{args.pulses} ({args.vpulse}V, {args.pw_us} us) -> {r_post_pulse:.6g} Ohm")
            rows.append({
                "timestamp_utc": ts,
                "phase": "pulse",
                "step": p_idx,
                "word": args.word,
                "bit": args.bit,
                "voltage_v": args.vpulse,
                "pulse_width_s": pw_s,
                "readmode": args.readmode,
                "resistance_ohm": r_post_pulse,
            })

        # Re-assert read mode & Vread after pulsing before starting the read sequence
        read_mode_code = 3 if (args.vread < 0 and args.readmode == 2) else int(args.readmode)
        for cmd in ["01\n", f"{read_mode_code}\n", f"{float(args.vread):f}\n"]:
            arc.write_b(cmd)
        arc.port.flush()
        drain_bytes(arc, wait_s=0.15)

        for r_idx in range(1, args.reads + 1):
            r_val = read_single_cell(
                arc,
                word=args.word,
                bit=args.bit,
                timeout_s=args.timeout,
            )
            ts = datetime.now(timezone.utc).isoformat()
            if r_idx == 1 or r_idx % 10 == 0 or r_idx == args.reads:
                print(f"Read {r_idx}/{args.reads} ({args.vread}V) -> {r_val:.6g} Ohm")
            rows.append({
                "timestamp_utc": ts,
                "phase": "read",
                "step": r_idx,
                "word": args.word,
                "bit": args.bit,
                "voltage_v": args.vread,
                "pulse_width_s": 0.0,
                "readmode": args.readmode,
                "resistance_ohm": r_val,
            })
            if args.delay > 0 and r_idx < args.reads:
                time.sleep(args.delay)
    finally:
        arc.close()

    if args.csv:
        with open(args.csv, "w", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "timestamp_utc",
                    "phase",
                    "step",
                    "word",
                    "bit",
                    "voltage_v",
                    "pulse_width_s",
                    "readmode",
                    "resistance_ohm",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved {len(rows)} rows to {args.csv}")


if __name__ == "__main__":
    main()
