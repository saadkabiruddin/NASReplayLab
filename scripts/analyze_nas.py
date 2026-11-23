#!/usr/bin/env python3
"""Export TShark-decoded LTE NAS carried in S1AP."""

import argparse
import csv
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("frame", "time_seconds", "direction", "message", "message_type")
DIRECTIONS = {"9": "DL", "11": "DL", "12": "UL", "13": "UL"}
NAS_TYPES = {"nas-eps.nas_msg_emm_type", "nas-eps.nas_msg_esm_type"}


def decode(capture):
    result = subprocess.run(
        [
            "tshark", "-r", str(capture), "-n",
            "-o", 'uat:user_dlts:"User 3 (DLT=150)","s1ap","0","","0",""',
            "-Y", "s1ap && (nas-eps.nas_msg_emm_type || nas-eps.nas_msg_esm_type)",
            "-T", "pdml",
        ],
        capture_output=True,
        check=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    for packet in ET.fromstring(result.stdout):
        frame = packet.find("./proto[@name='geninfo']/field[@name='num']").get("show")
        time = packet.find("./proto[@name='frame']/field[@name='frame.time_relative']").get("show")
        for s1ap in packet.findall("./proto[@name='s1ap']"):
            procedure = s1ap.find(".//field[@name='s1ap.procedureCode']")
            direction = DIRECTIONS.get(procedure.get("show") if procedure is not None else None, "unknown")
            for field in s1ap.iter("field"):
                if field.get("name") in NAS_TYPES:
                    name = field.get("showname").partition(": ")[2].rsplit(" (", 1)[0]
                    yield frame, time, direction, name, field.get("show")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "captures/lte_attach.pcap")
    parser.add_argument("--output", type=Path, default=ROOT / "results/nas_messages.csv",
                        help="new CSV path, which must not already exist")
    args = parser.parse_args()
    if not args.input.is_file():
        parser.exit(1, f"Capture not found: {args.input}\n")
    try:
        rows = list(decode(args.input))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)
    except subprocess.CalledProcessError as exc:
        parser.exit(1, f"TShark failed ({exc.returncode}): {exc.stderr.decode(errors='replace').strip()}\n")
    except FileNotFoundError as exc:
        parser.exit(1, f"Missing executable or path: {exc.filename}\n")
    except (OSError, ET.ParseError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Saved {len(rows)} decoded NAS messages to {args.output}")


if __name__ == "__main__":
    main()
