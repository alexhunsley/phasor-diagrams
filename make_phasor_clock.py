import math
import subprocess


SVG_DEFS = '''  <defs>
    <marker id="arrowV" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto" markerUnits="userSpaceOnUse">
      <polygon points="0 0, 8 3, 0 6" fill="red"/>
    </marker>
    <marker id="arrowI" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto" markerUnits="userSpaceOnUse">
      <polygon points="0 0, 8 3, 0 6" fill="blue"/>
    </marker>
  </defs>'''


def make_svg(width, height, *content_blocks, border=0):
    inner = "\n".join(content_blocks)
    if border:
        inner = f'<g transform="translate({border},{border})">\n{inner}\n</g>'
    w, h = width + 2 * border, height + 2 * border
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">\n{SVG_DEFS}\n{inner}\n</svg>'


def save_svg_and_png(svg, base_path):
    svg_path = base_path + ".svg"
    png_path = base_path + ".png"
    with open(svg_path, "w") as f:
        f.write(svg)
    subprocess.run(["rsvg-convert", svg_path, "-o", png_path], check=True)
    return svg_path, png_path


def _legend_svg(cx, y, legend):
    lines = [legend] if isinstance(legend, str) else legend
    tspans = "".join(
        f'<tspan x="{cx}" dy="{"0" if i == 0 else "1.4em"}">{line}</tspan>'
        for i, line in enumerate(lines)
    )
    return f'\n  <text x="{cx}" y="{y}" text-anchor="middle" font-family="sans-serif" font-size="13" fill="black">{tspans}</text>'


def phasor_clock(cx, cy, outer_radius, angle_v_deg, radius_v_pc, angle_i_deg, radius_i_pc,
                 legend=None, legend_gap=10, stroke_width=1.5):
    def endpoint(angle_deg, radius_pc):
        a = math.radians(angle_deg)
        return cx + outer_radius * radius_pc * math.cos(a), cy - outer_radius * radius_pc * math.sin(a)

    def label_position(angle_deg, x_tip, y_tip, side, along=6, perp=11, margin=12):
        # Place the label near the arrow tip, nudged a little further along the
        # arrow and offset perpendicular to it. Offsetting V and I to opposite
        # sides keeps them from overlapping each other (when their arrows share
        # an angle). Finally pull the label back along the radius if needed so it
        # always sits a margin inside the outer circle rather than on top of it.
        a = math.radians(angle_deg)
        px = math.cos(a + math.pi / 2)
        py = -math.sin(a + math.pi / 2)
        x = x_tip + along * math.cos(a) + side * perp * px
        y = y_tip - along * math.sin(a) + side * perp * py
        dx, dy = x - cx, y - cy
        dist = math.hypot(dx, dy)
        max_dist = outer_radius - margin
        if dist > max_dist:
            scale = max_dist / dist
            x, y = cx + dx * scale, cy + dy * scale
        return x, y

    xv, yv = endpoint(angle_v_deg, radius_v_pc)
    xi, yi = endpoint(angle_i_deg, radius_i_pc)
    lvx, lvy = label_position(angle_v_deg, xv, yv, side=+1)
    lix, liy = label_position(angle_i_deg, xi, yi, side=-1)

    return (
        f'  <circle cx="{cx}" cy="{cy}" r="{outer_radius}" stroke="black" stroke-width="1.5" fill="none"/>\n'
        f'  <line x1="{cx}" y1="{cy}" x2="{xv:.2f}" y2="{yv:.2f}" stroke="red" stroke-width="{stroke_width}" marker-end="url(#arrowV)"/>\n'
        f'  <text x="{lvx:.2f}" y="{lvy:.2f}" text-anchor="middle" dominant-baseline="middle" font-family="serif" font-size="14" font-weight="bold" fill="red">V</text>\n'
        f'  <line x1="{cx}" y1="{cy}" x2="{xi:.2f}" y2="{yi:.2f}" stroke="blue" stroke-width="{stroke_width}" marker-end="url(#arrowI)"/>\n'
        f'  <text x="{lix:.2f}" y="{liy:.2f}" text-anchor="middle" dominant-baseline="middle" font-family="serif" font-size="14" font-weight="bold" fill="blue">I</text>\n'
        f'  <circle cx="{cx}" cy="{cy}" r="3" fill="black"/>'
        + (_legend_svg(cx, cy + outer_radius + legend_gap, legend) if legend else '')
    )


LEGEND_FONT_SIZE = 13
LEGEND_LINE_HEIGHT = LEGEND_FONT_SIZE * 1.4


def _legend_line_count(spec):
    if len(spec) < 5 or spec[4] is None:
        return 0
    return len(spec[4]) if isinstance(spec[4], list) else 1


def make_clock_row_svg(clock_specs, title, clock_size=150, padding=20,
                       border=20, legend_gap=26,
                       title_pad_above=20, title_pad_below=0):
    """Render one three-clock section as its own SVG."""
    grid_cols = len(clock_specs)
    outer_radius = 0.9 * clock_size / 2
    cell_w = clock_size + 2 * padding
    row_width = grid_cols * cell_w

    max_lines = max((_legend_line_count(s) for s in clock_specs), default=0)
    legend_h = (
        legend_gap + LEGEND_FONT_SIZE + (max_lines - 1) * LEGEND_LINE_HEIGHT
        if max_lines else 0
    )
    cell_height = clock_size + legend_h + 2 * padding
    title_space = title_pad_above + title_pad_below
    total_height = title_space + cell_height

    blocks = [
        f'  <text x="{row_width / 2}" y="{title_pad_above}"'
        f' text-anchor="middle" font-family="sans-serif" font-size="14"'
        f' font-weight="bold" fill="black">{title}</text>'
    ]

    for col, spec in enumerate(clock_specs):
        cx = col * cell_w + padding + clock_size / 2
        cy = title_space + padding + clock_size / 2
        blocks.append(
            phasor_clock(cx, cy, outer_radius, *spec, legend_gap=legend_gap)
        )

    return make_svg(row_width, total_height, *blocks, border=border)


if __name__ == "__main__":
    sections = [
        (
            "Standalone component examples",
            "phasor_clock_standalone_components",
            [
                (0, 0.80, 0, 0.65, ["Resistor", "(V and I in phase)"]),
                (0, 0.45, -90, 0.60, ["Inductor", "(I lags V by 90°)"]),
                (0, 0.90, 90, 0.30, ["Capacitor", "(I leads V by 90°)"]),
            ],
        ),
        (
            "Components in resonant Series RLC (reactive voltages cancel)",
            "phasor_clock_series_resonance",
            [
                (0, 0.65, 0, 0.65, ["Resistor", "(unchanged)"]),
                (90, 0.55, 0, 0.65, ["Inductor at resonance", "(V leads I 90°, |V_L|=|V_C|)"]),
                (-90, 0.55, 0, 0.65, ["Capacitor at resonance", "(V lags I 90°, cancels V_L)"]),
            ],
        ),
        (
            "Components in resonant Parallel RLC (reactive currents cancel)",
            "phasor_clock_parallel_resonance",
            [
                (0, 0.75, 0, 0.65, ["Resistor", "(unchanged)"]),
                (0, 0.75, -90, 0.55, ["Inductor at resonance", "(I lags V 90°, |I_L|=|I_C|)"]),
                (0, 0.75, 90, 0.55, ["Capacitor at resonance", "(I leads V 90°, cancels I_L)"]),
            ],
        ),
    ]

    for title, base_path, clock_specs in sections:
        svg = make_clock_row_svg(clock_specs, title)
        save_svg_and_png(svg, base_path)
