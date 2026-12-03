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


def group_by_frame(rows):
    """Merge messages that share a frame and direction (EMM with embedded ESM)."""
    groups = []
    for frame, time, direction, message in rows:
        if groups and groups[-1][0] == frame and groups[-1][2] == direction:
            groups[-1][3].append(message)
        else:
            groups.append((frame, time, direction, [message]))
    return groups


PHASES = [
    ("identity", "Identity"),
    ("authentication", "Auth."),
    ("security mode", "Security"),
    ("attach accept", "Attach"),
    ("attach complete", "Attach"),
]


def phase_of(messages):
    first = messages[0].lower()
    for key, name in PHASES:
        if first.startswith(key):
            return name
    return None


def draw(rows, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Rectangle

    # Sized for one column of a two-column paper, so text prints at its real size.
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
        "font.size": 7,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })
    colors = {"UL": "#1d4ed8", "DL": "#0f766e", "unknown": "#475569"}
    ink, muted, lifeline = "#1e293b", "#334155", "#94a3b8"
    security = "#b45309"
    groups = group_by_frame(rows)
    t0 = groups[0][1]
    heights = [0.15 + 0.10 * len(messages) for *_, messages in groups]
    has_smc = any(m.lower() == "security mode command" for *_, ms in groups for m in ms)
    gap = 0.11 if has_smc else 0.0
    total = sum(heights) + gap
    fig, ax = plt.subplots(figsize=(3.45, 0.5 + total))

    # Row positions first, so phase bands can be drawn underneath everything.
    rows_y, y = [], total
    for (frame, time, direction, messages), height in zip(groups, heights):
        top_y, bottom_y = y, y - height
        boundary = None
        if any(m.lower() == "security mode command" for m in messages):
            boundary = bottom_y - gap / 2
            y -= gap
        rows_y.append((top_y, bottom_y, bottom_y + 0.05, boundary))
        y -= height

    # Light bands grouping each NAS procedure, labelled on the left edge.
    spans, row_fill = [], []
    for (_, _, _, messages), (top_y, bottom_y, _, _) in zip(groups, rows_y):
        name = phase_of(messages)
        if name and spans and spans[-1][0] == name:
            spans[-1][2] = bottom_y
        elif name:
            spans.append([name, top_y, bottom_y])
        row_fill.append(len(spans) - 1 if name else None)
    fills = ["#f1f5f9", "#e6edf5"]
    row_fill = [fills[i % 2] if i is not None else "white" for i in row_fill]
    for index, (name, top_y, bottom_y) in enumerate(spans):
        ax.add_patch(Rectangle((-0.04, bottom_y + 0.005), 1.08, top_y - bottom_y - 0.01,
                               facecolor=fills[index % 2], edgecolor="none", zorder=0))
        ax.text(-0.36, (top_y + bottom_y) / 2, name, rotation=90, ha="center", va="center",
                color=muted, fontsize=5.8, style="italic")
        ax.plot([-0.31, -0.31], [bottom_y + 0.02, top_y - 0.02], color="#cbd5e1", lw=0.6)

    # Lifelines with boxed headers.
    top = total + 0.03
    for x, label, width in [(0.0, "UE", 0.16), (0.5, "eNodeB", 0.30), (1.0, "MME", 0.20)]:
        ax.vlines(x, 0, top, color=lifeline, linewidth=0.8,
                  linestyles=(0, (3, 2)) if x == 0.5 else "solid", zorder=1)
        ax.add_patch(FancyBboxPatch((x - width / 2, top + 0.02), width, 0.13,
                                    boxstyle="round,pad=0.0,rounding_size=0.03",
                                    facecolor="#e2e8f0", edgecolor=lifeline, linewidth=0.7,
                                    zorder=2))
        ax.text(x, top + 0.085, label, ha="center", va="center", weight="bold",
                fontsize=7.2, color=ink, zorder=3)
    ax.text(-0.10, top + 0.085, "ms", ha="right", va="center", color=muted, fontsize=6.2)
    ax.text(1.12, top + 0.085, "frame", ha="left", va="center", color=muted, fontsize=6.2)

    for (frame, time, direction, messages), (_, _, arrow_y, boundary), fill in zip(
            groups, rows_y, row_fill):
        color = colors.get(direction, colors["unknown"])
        if direction in {"UL", "DL"}:
            start, end = (0.0, 1.0) if direction == "UL" else (1.0, 0.0)
            ax.annotate("", (end, arrow_y), (start, arrow_y), zorder=3,
                        arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.0,
                                    "mutation_scale": 7, "shrinkA": 0, "shrinkB": 0})
        else:
            messages = [m + " [direction unknown]" for m in messages]
        label = "\n".join(m[0].upper() + m[1:] for m in messages)
        ax.text(0.5, arrow_y + 0.022, label, ha="center", va="bottom", color=color,
                linespacing=1.15, zorder=4,
                fontsize=6.6 if max(len(m) for m in messages) <= 36 else 6.1,
                bbox={"facecolor": fill, "edgecolor": "none", "pad": 0.3})
        ax.text(-0.10, arrow_y, f"{(time - t0) * 1000:.1f}", ha="right", va="center",
                color=ink, fontsize=6.4)
        ax.text(1.12, arrow_y, f"#{frame}", ha="left", va="center", color=ink, fontsize=6.4)
        if boundary is not None:
            ax.hlines(boundary, -0.04, 1.04, color=security, linewidth=0.8,
                      linestyles=(0, (2, 1.5)), zorder=2)
            ax.text(0.5, boundary, " NAS security active from here ", ha="center", va="center",
                    color=security, fontsize=6, style="italic", zorder=4,
                    bbox={"facecolor": "white", "edgecolor": security, "linewidth": 0.5,
                          "boxstyle": "round,pad=0.15"})

    ax.set(xlim=(-0.42, 1.30), ylim=(-0.03, top + 0.18))
    ax.axis("off")
    output.parent.mkdir(parents=True, exist_ok=True)
    fmt = output.suffix.lstrip(".").lower() or "png"
    with output.open("xb") as stream:
        fig.savefig(stream, format=fmt, dpi=300, bbox_inches="tight", pad_inches=0.02)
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
