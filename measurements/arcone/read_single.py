import argparse
import glob
import struct
import time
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


def configure_arc(
    arc: instrument.ArC1,
    cfg: instrument.HWConfig,
    full_config: bool = False,
    settle_s: float = 0.3,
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
            f"No firmware response to 999\\n on {arc.port.port}. "
            "If USB-CDC is wedged, unplug and replug the ArC ONE USB cable."
        )
    fw = struct.unpack("<2H", fw_raw[:4])

    if full_config:
        setup_cmds = [
            "0\n",
            f"{int(cfg.cycles)}\n",
            f"{int(cfg.words)}\n",
            f"{int(cfg.bits)}\n",
            f"{int(cfg.readmode)}\n",
            f"{int(cfg.sessionmode)}\n",
            f"{int(cfg.sneakpath)}\n",
            f"{float(cfg.Vread):f}\n",
        ]
        for cmd in setup_cmds:
            arc.write_b(cmd)
        arc.port.flush()
        drain_bytes(arc, wait_s=0.25)

    read_mode_code = 3 if (cfg.Vread < 0 and cfg.readmode == 2) else int(cfg.readmode)
    for cmd in ["01\n", f"{read_mode_code}\n", f"{float(cfg.Vread):f}\n"]:
        arc.write_b(cmd)
    arc.port.flush()
    drain_bytes(arc, wait_s=0.2)

    return fw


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

    deadline = time.monotonic() + timeout_s
    buf = bytearray()
    while len(buf) < 4 and time.monotonic() < deadline:
        avail = arc.port.in_waiting
        if avail > 0:
            buf.extend(arc.port.read(min(avail, 4 - len(buf))))
            if buf == b"1\n":
                buf.clear()
        else:
            time.sleep(0.01)

    if len(buf) < 4:
        raise TimeoutError(
            f"Timed out after {timeout_s}s reading ({word}, {bit}); "
            f"received {len(buf)} byte(s): {bytes(buf)!r}"
        )

    val = struct.unpack("<f", bytes(buf[:4]))[0]
    return float(np.float32(val))


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a single cell resistance on ArC ONE.")
    parser.add_argument("--port", default=None, help="Serial port (defaults to first /dev/cu.usbmodem*)")
    parser.add_argument("--word", type=int, default=1, help="Wordline index (1-based)")
    parser.add_argument("--bit", type=int, default=1, help="Bitline index (1-based)")
    parser.add_argument("--vread", type=float, default=0.2, help="Read voltage in volts (default: 0.2)")
    parser.add_argument("--readmode", type=int, default=2, help="Read mode: 0=Classic, 1=TIA, 2=TIA4P (default: 2)")
    parser.add_argument("--full-config", action="store_true", help="Also send '0\\n' hardware configuration block")
    parser.add_argument("--timeout", type=float, default=3.0, help="Read timeout in seconds (default: 3.0)")
    args = parser.parse_args()

    port = find_port(args.port)
    cfg = instrument.HWConfig(
        words=32,
        bits=32,
        cycles=50,
        readmode=args.readmode,
        sessionmode=0,
        sneakpath=1,
        Vread=args.vread,
    )

    arc = instrument.ArC1(port)
    try:
        fw = configure_arc(arc, cfg, full_config=args.full_config)
        resistance = read_single_cell(arc, args.word, args.bit, timeout_s=args.timeout)
        print(
            f"[FW {fw[0]}.{fw[1]}] W={args.word}, B={args.bit} | "
            f"Vread={args.vread}V | readmode={args.readmode} -> {resistance:.6g} Ohm"
        )
    finally:
        arc.close()


if __name__ == "__main__":
    main()
