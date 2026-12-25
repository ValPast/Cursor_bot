#!/usr/bin/env python3
"""Скачать журнал логгера в CSV и выставить часы.

pip install pyserial
python fetch.py COM5 --settime            # выставить часы по компьютеру
python fetch.py /dev/ttyUSB0 -o data.csv  # скачать журнал
"""
import argparse
import sys
import time

import serial


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port")
    ap.add_argument("-o", "--out", help="файл CSV")
    ap.add_argument("--settime", action="store_true")
    a = ap.parse_args()
    if not (a.out or a.settime):
        ap.error("нужно -o ФАЙЛ и/или --settime")

    with serial.Serial(a.port, 115200, timeout=0.5) as s:
        # Сброс, чтобы разбудить спящий логгер (RTS -> EN).
        s.dtr, s.rts = False, True
        time.sleep(0.1)
        s.rts = False
        time.sleep(6)  # старт, первый замер, мигание
        s.reset_input_buffer()

        if a.settime:
            s.write(time.strftime("settime %Y-%m-%d %H:%M:%S\n").encode())
            reply = s.read_until(b"\n").decode(errors="replace").strip()
            print("Часы:", reply or "нет ответа")
            if reply != "OK":
                sys.exit(1)

        if a.out:
            s.write(b"dump\n")
            rows, quiet = [], 0
            while quiet < 10:
                line = s.readline().decode(errors="replace").strip()
                if not line:
                    quiet += 1
                    continue
                quiet = 0
                if line.startswith("#END"):
                    break
                rows.append(line)
            else:
                sys.exit("Журнал не дочитан: нет ответа. Нажмите RST и повторите.")
            declared = int(line.split("records=")[1].split()[0])
            if len(rows) - 1 != declared:
                sys.exit(f"Принято {len(rows) - 1} строк из {declared}. Повторите.")
            with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(rows) + "\n")
            print(f"{a.out}: {line[5:]}")


if __name__ == "__main__":
    main()
