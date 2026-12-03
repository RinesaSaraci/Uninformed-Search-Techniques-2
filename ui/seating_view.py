"""SVG rendering of round tables with seats coloured by gender."""

from __future__ import annotations

import math
from html import escape

from ai_solver.sat_seating.model import Guest

MALE, FEMALE, EMPTY = "#2563EB", "#EA580C", "#D1D5DB"
TABLE_OK, TABLE_BAD = "#ECFDF5", "#FEE2E2"


def table_svg(index: int, guests: list[Guest], capacity: int, max_diff: int,
              highlight: set[int] | None = None, size: int = 210) -> str:
    """One round table: seats around it, guest id inside each seat, name on hover."""
    cx = cy = size / 2
    r_table = size * 0.25
    r_ring = size * 0.38
    r_seat = min(size * 0.075, math.pi * r_ring / max(capacity, 1) * 0.85)
    men = sum(g.gender == "M" for g in guests)
    women = len(guests) - men
    ok = len(guests) == capacity and abs(men - women) <= max_diff
    highlight = highlight or set()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="100%" '
           f'style="max-width:{size}px;font-family:sans-serif">',
           f'<circle cx="{cx}" cy="{cy}" r="{r_table}" fill="{TABLE_OK if ok else TABLE_BAD}" '
           f'stroke="#9CA3AF" stroke-width="1.5"/>',
           f'<text x="{cx}" y="{cy - 4}" font-size="{size * 0.075:.0f}" font-weight="700" '
           f'text-anchor="middle" fill="#374151">T{index + 1}</text>',
           f'<text x="{cx}" y="{cy + size * 0.07:.0f}" font-size="{size * 0.058:.0f}" text-anchor="middle">'
           f'<tspan fill="{MALE}">{men}M</tspan><tspan fill="#6B7280"> · </tspan>'
           f'<tspan fill="{FEMALE}">{women}F</tspan></text>']
    seats = max(capacity, len(guests))
    for k in range(seats):
        a = -math.pi / 2 + 2 * math.pi * k / seats
        sx, sy = cx + r_ring * math.cos(a), cy + r_ring * math.sin(a)
        if k < len(guests):
            g = guests[k]
            color = MALE if g.gender == "M" else FEMALE
            stroke = ' stroke="#111827" stroke-width="2.5"' if g.id in highlight else ""
            out.append(f'<g><title>{escape(g.label)}</title>'
                       f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r_seat:.1f}" fill="{color}"{stroke}/>'
                       f'<text x="{sx:.1f}" y="{sy + r_seat * 0.38:.1f}" font-size="{r_seat * 0.95:.0f}" '
                       f'text-anchor="middle" fill="white" font-weight="600">{g.id}</text></g>')
        else:
            out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r_seat:.1f}" fill="none" '
                       f'stroke="{EMPTY}" stroke-width="2" stroke-dasharray="3 2"/>')
    out.append("</svg>")
    return "".join(out)


LEGEND = (f'<span style="color:{MALE}">●</span> mashkull &nbsp; <span style="color:{FEMALE}">●</span> femër '
          f'&nbsp; <span style="color:#9CA3AF">◌</span> vend bosh &nbsp; numri = ID e mysafirit '
          f'(kaloni me maus për emrin)')
