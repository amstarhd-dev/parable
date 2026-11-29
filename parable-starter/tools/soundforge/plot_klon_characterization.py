"""Draw the SF-REC-002 plots from sine.csv using only the Python standard library."""
import cmath
import csv
import math
import sys
from pathlib import Path


def phasor(row, name):
    return complex(float(row[name + "_re"]), float(row[name + "_im"]))


def db(value):
    return 20 * math.log10(max(abs(value), 1e-15))


def draw(root):
    with (root / "sine.csv").open() as stream:
        rows = [row for row in csv.DictReader(stream) if row["settle_frames"] == "9600"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1170 1015" '
        'font-family="sans-serif" font-size="12" fill="#263347">',
        '<title>SF-011 Klon controlled sine measurements at 48 kHz</title>',
        '<rect width="100%" height="100%" fill="white"/>',
    ]

    def label(x, y, value, extra=""):
        svg.append(f'<text x="{x}" y="{y}" {extra}>{value}</text>')

    def chart(col, panel, title, limits, series):
        x0, y0 = 60 + 390 * col, 74 + 235 * panel
        width, height = 300, 155
        low, high = limits

        def x(hz):
            return x0 + width * math.log(hz / 40) / math.log(10000 / 40)

        def y(value):
            return y0 + height * (high - value) / (high - low)

        label(x0, y0 - 13, title, 'font-weight="bold"')
        clip = f"chart-{col}-{panel}"
        svg.append(f'<clipPath id="{clip}"><rect x="{x0}" y="{y0}" width="{width}" height="{height}"/></clipPath>')
        for fraction in (0, .25, .5, .75, 1):
            value = low + fraction * (high - low)
            yy = y(value)
            svg.append(f'<path d="M{x0} {yy}h{width}" stroke="#dce1e9"/>')
            label(x0 - 5, yy + 4, f"{value:g}", 'text-anchor="end"')
        for hz in (40, 100, 1000, 10000):
            xx = x(hz)
            svg.append(f'<path d="M{xx:.1f} {y0}v{height}" stroke="#dce1e9"/>')
            label(f"{xx:.1f}", y0 + height + 17, str(hz), 'text-anchor="middle"')
        palette = ("#335db0", "#087d69", "#a94d00", "#8f368c", "#a12944", "#555b68", "#116789")
        for index, (name, values, dashed) in enumerate(series):
            points = " ".join(f"{x(hz):.1f},{y(v):.1f}" for hz, v in values)
            color = palette[index]
            dash = ' stroke-dasharray="4 3"' if dashed else ""
            svg.append(f'<polyline points="{points}" stroke="{color}" stroke-width="1.8" '
                       f'fill="none" clip-path="url(#{clip})"{dash}/>')
            label(x0 + 74 * (index % 4), y0 + height + 36 + 14 * (index // 4),
                  name, f'fill="{color}" font-size="10"')

    def series(rows, measure):
        return [(int(row["hz"]), measure(row)) for row in rows]

    def phase(rows):
        values = []
        previous = None
        for row in rows:
            hz = int(row["hz"])
            raw = phasor(row, "jack") / phasor(row, "input")
            angle = cmath.phase(raw * cmath.exp(2j * math.pi * hz * 48 / 48000))
            if previous is not None:
                angle = previous + math.remainder(angle - previous, 2 * math.pi)
            previous = angle
            values.append((hz, math.degrees(angle)))
        return values

    label(60, 27, "SF-011 Klon · 48 kHz · Treble and Level at 50%", 'font-size="20" font-weight="bold"')
    for col, gain in enumerate(("0", "0.5", "0.95")):
        grid = {level: [row for row in rows if row["gain"] == gain and row["input_peak_V"] == level]
                for level in ("0.005", "0.025", "0.2", "0.4")}
        chart(col, 0, f"Gain {gain} · jack gain (dB V/V)", (-40, 40), [
            (level + " V", series(records, lambda r: db(phasor(r, "jack") / phasor(r, "input"))), level == "0.005")
            for level, records in grid.items()
        ])
        chart(col, 1, "Jack phase (degrees, FIR delay removed)", (-360, 180), [
            (level + " V", phase(records), level == "0.005") for level, records in grid.items()
        ])
        harmonics = [
            (f"H{harmonic}, .4 V",
             series([r for r in grid["0.4"] if r[f"H{harmonic}_re"]],
                    lambda r: db(phasor(r, f"H{harmonic}") / phasor(r, "jack"))), False)
            for harmonic in range(2, 6)
        ]
        for level in ("0.005", "0.025", "0.2"):
            harmonics.append(("H3, " + level, series(
                [r for r in grid[level] if r["H3_re"]],
                lambda r: db(phasor(r, "H3") / phasor(r, "jack"))), True))
        chart(col, 2, "Jack harmonic peaks (dBc)", (-140, 0), harmonics)
        chart(col, 3, "Loaded pre-tone contributions (.2 V, dBV)", (-90, 10), [
            (name, series(grid["0.2"], lambda r: db(phasor(r, name))), name == "sum")
            for name in ("drive", "clean1", "clean2", "sum")
        ])
    label(60, 1003, "Horizontal axis is input frequency (Hz). Missing harmonics reach or exceed Nyquist. Internal taps are phase 11.")
    svg.append("</svg>")
    (root / "response.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
