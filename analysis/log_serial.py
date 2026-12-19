"""Save the Arduino's CSV readings to a file.

Usage:
    pip install pyserial
    python analysis/log_serial.py --port /dev/cu.usbmodem1101      (macOS)
    python analysis/log_serial.py --port COM3                       (Windows)

Close the Arduino IDE Serial Monitor first (only one program can use the port).
You can type the same commands as in the Serial Monitor here, e.g.
    site S2-Maize
    read
Press Ctrl+C to stop. Readings are appended to data/readings_<date>.csv with a
timestamp column added.
"""

import argparse
import datetime as dt
import os
import sys
import threading

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("pyserial is missing: pip install pyserial")

HEADER = "timestamp,site,sample,ph,nitrogen_mgkg,phosphorus_mgkg,potassium_mgkg"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def forward_keyboard(port):
    for line in sys.stdin:
        port.write((line.strip() + "\n").encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", help="serial port; omit to list ports")
    parser.add_argument("--baud", type=int, default=9600)
    parser.add_argument("--out", default=os.path.join(
        ROOT, "data", f"readings_{dt.date.today().isoformat()}.csv"))
    args = parser.parse_args()

    if not args.port:
        print("Available ports:")
        for p in list_ports.comports():
            print(f"  {p.device}  {p.description}")
        print("\nRun again with --port <device>")
        return

    new_file = not os.path.exists(args.out)
    with serial.Serial(args.port, args.baud, timeout=1) as port, \
            open(args.out, "a", encoding="utf-8") as out:
        if new_file:
            out.write(HEADER + "\n")
        print(f"Logging to {args.out}  (Ctrl+C to stop)")
        threading.Thread(target=forward_keyboard, args=(port,), daemon=True).start()
        try:
            while True:
                line = port.readline().decode(errors="ignore").strip()
                if not line:
                    continue
                print(line)
                if line.startswith("#") or line.startswith("site,"):
                    continue  # status message or the Arduino's own header
                if line.count(",") == 5:
                    out.write(f"{dt.datetime.now().isoformat(timespec='seconds')},{line}\n")
                    out.flush()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
