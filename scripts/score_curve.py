"""Draws docs/score_curve.svg from state/loops.csv: evaluator score per loop, broken where the visual scale was reset.
Run: python3 scripts/score_curve.py"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESETS = (30, 48, 49)     # loops where the visual scale was set fresh, see "rebaseline" in state/STATE.json
W, H, L, R, T, B = 860, 340, 44, 20, 40, 40


def main():
    rows = [(int(r["loop"]), int(r["score"])) for r in csv.DictReader(open(os.path.join(ROOT, "state", "loops.csv"), encoding="utf-8")) if r["decision"] == "KEEP"]
    last = rows[-1][0]

    def x(n):
        return L + (n - 1) / (last - 1) * (W - L - R)

    def y(s):
        return H - B - s / 100 * (H - T - B)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui, sans-serif" font-size="12">',
           '<style>.bg{fill:#fff}.ink{fill:#333}.dim{fill:#666}.grid{stroke:#e3e3e3}.line{stroke:#2a78d6}.dot{fill:#2a78d6}'
           '@media (prefers-color-scheme:dark){.bg{fill:#161b22}.ink{fill:#e6e6e6}.dim{fill:#a0a0a0}.grid{stroke:#30363d}.line{stroke:#5a9ff0}.dot{fill:#5a9ff0}}</style>',
           f'<rect class="bg" width="{W}" height="{H}"/><text class="ink" x="{L}" y="22" font-size="15" font-weight="600">Score per loop, out of 100</text>']
    for s in (0, 25, 50, 75, 100):
        out.append(f'<line class="grid" x1="{L}" x2="{W - R}" y1="{y(s):.1f}" y2="{y(s):.1f}"/><text class="dim" x="{L - 8}" y="{y(s) + 4:.1f}" text-anchor="end">{s}</text>')
    for n in range(10, last + 1, 10):
        out.append(f'<text class="dim" x="{x(n):.1f}" y="{H - 16}" text-anchor="middle">{n}</text>')
    out.append(f'<text class="dim" x="{x(1):.1f}" y="{H - 16}" text-anchor="middle">1</text><text class="dim" x="{L + 26}" y="{H - 16}">loop</text>')
    run, runs = [], []
    for n, s in rows:
        if n in RESETS and run:
            runs.append(run)
            run = []
        run.append((n, s))
    runs.append(run)
    for run in runs:
        out.append(f'<polyline class="line" fill="none" stroke-width="2" points="{" ".join(f"{x(n):.1f},{y(s):.1f}" for n, s in run)}"/>')
        out += [f'<circle class="dot" cx="{x(n):.1f}" cy="{y(s):.1f}" r="3"><title>Loop {n}: {s}</title></circle>' for n, s in run]
    marks = [(30, "Loop 30: stricter picture scale"), (48, "Loops 48 and 49: scale corrected again")]
    for i, (n, text) in enumerate(marks):
        out.append(f'<line class="grid" stroke-dasharray="3 3" x1="{x(n - 0.5):.1f}" x2="{x(n - 0.5):.1f}" y1="{T}" y2="{H - B}"/>'
                   f'<text class="dim" x="{x(n - 0.5) - 6:.1f}" y="{H - B - 14 - 18 * i}" text-anchor="end">{text}</text>')
    n, s = rows[-1]
    out.append(f'<text class="ink" x="{x(n):.1f}" y="{y(s) + 24:.1f}" text-anchor="end" font-weight="600">{s}</text></svg>')
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "score_curve.svg"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("SCORE_CURVE", len(rows), "loops, last", rows[-1])


if __name__ == "__main__":
    main()
