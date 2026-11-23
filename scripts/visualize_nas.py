#!/usr/bin/env python3
"""Draw a logical LTE NAS sequence from the analyzer CSV."""

import argparse
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = {"frame", "time_seconds", "direction", "message"}


def read_messages(path):
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError("Expected analyzer columns: " + ", ".join(sorted(REQUIRED)))
        rows = []
        for line, row in enumerate(reader, start=2):
            try:
                frame = int(row["frame"])
                time = float(row["time_seconds"])
                direction = row["direction"]
                message = row["message"].strip()
                if frame < 1 or not math.isfinite(time) or not message or direction not in {"UL", "DL", "unknown"}:
                    raise ValueError()
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f"Invalid NAS record on CSV line {line}") from exc
            rows.append((frame, time, direction, message))
    if not rows:
        raise ValueError("The CSV contains no NAS messages")
    return sorted(rows, key=lambda row: row[0])


def draw(rows, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, max(5, 1.9 + len(rows) * 0.44)))
    for x, label in [(0, "UE"), (0.5, "eNodeB"), (1, "EPC / MME")]:
        ax.vlines(x, 0.5, len(rows) + 0.8, color="#94a3b8",
                  linestyles="dashed" if x == 0.5 else "solid")
        ax.text(x, len(rows) + 1.1, label, ha="center", weight="bold")
    for index, (frame, time, direction, message) in enumerate(rows):
        y = len(rows) - index
        if direction in {"UL", "DL"}:
            start, end = (0, 1) if direction == "UL" else (1, 0)
            color = "#1d4ed8" if direction == "UL" else "#0f766e"
            ax.annotate("", (end, y), (start, y), arrowprops={"arrowstyle": "->", "color": color})
        else:
            color = "#475569"
            message += " [direction unknown]"
        ax.text(0.5, y + 0.18, f"{message}  ·  #{frame}  ·  {time:.6f} s",
                ha="center", fontsize=9, color=color,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    ax.set(xlim=(-0.12, 1.12), ylim=(0.3, len(rows) + 1.6))
    ax.axis("off")
    ax.set_title("LTE NAS signaling through the eNodeB\nLogical flow · capture-relative timestamps", pad=16)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        fig.savefig(stream, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results/nas_messages.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results/nas_sequence.png",
                        help="new PNG path, which must not already exist")
    args = parser.parse_args()
    try:
        draw(read_messages(args.input), args.output)
    except (ImportError, OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Saved visualization to {args.output}")


if __name__ == "__main__":
    main()
