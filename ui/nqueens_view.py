"""SVG rendering of a Blocked N-Queens board (solution or a single A* step)."""

from __future__ import annotations

import math
from collections.abc import Iterable

from ai_solver.nqueens.model import Board

LIGHT, DARK = "#EEF0F8", "#D3D8EA"
BLOCK, HATCH = "#3F3F46", "#71717A"
QUEEN, QUEEN_SOL, SOL_BG = "#4338CA", "#15803D", "#BBF7D0"
ATTACK = "rgba(239,68,68,0.20)"
CHILD, PRUNED, ROW = "#16A34A", "#DC2626", "#F59E0B"


def board_svg(
    board: Board,
    queens: Iterable[tuple[int, int]] = (),
    *,
    solution: bool = False,
    show_attacks: bool = False,
    active_row: int | None = None,
    children: Iterable[tuple[int, float | None]] = (),
    max_px: int = 460,
) -> str:
    """Return an inline SVG string.

    queens:       queens to draw (row, col)
    solution:     highlight queens as the final solution (green)
    show_attacks: shade cells attacked by the drawn queens
    active_row:   row being expanded (outlined), with ``children`` =
                  [(col, h or None)]: green dot + h for inserted successors,
                  red cross for successors pruned with h = inf
    """
    n = board.n
    s = max(18, min(56, max_px // n))
    pad = 18
    size = n * s
    qs = list(queens)
    qset = set(qs)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size + pad} {size + pad}" '
           f'width="{size + pad}" style="max-width:100%;height:auto;font-family:sans-serif">',
           f'<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" '
           f'patternTransform="rotate(45)"><rect width="6" height="6" fill="{BLOCK}"/>'
           f'<line x1="0" y1="0" x2="0" y2="6" stroke="{HATCH}" stroke-width="2"/></pattern></defs>']

    def attacked(r: int, c: int) -> bool:
        return any(qc == c or qr == r or abs(qr - r) == abs(qc - c) for qr, qc in qs)

    for r in range(n):
        for c in range(n):
            x, y = pad + c * s, pad + r * s
            fill = LIGHT if (r + c) % 2 == 0 else DARK
            if solution and (r, c) in qset:
                fill = SOL_BG
            if board.is_blocked(r, c):
                fill = "url(#hatch)"
            out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{fill}"/>')
            if show_attacks and not board.is_blocked(r, c) and (r, c) not in qset and attacked(r, c):
                out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{ATTACK}"/>')

    # coordinates (1-based, as in the ASP format)
    fs = max(9, s // 4)
    for i in range(n):
        out.append(f'<text x="{pad + i * s + s / 2}" y="{pad - 5}" font-size="{fs}" '
                   f'text-anchor="middle" fill="#8B8FA3">{i + 1}</text>')
        out.append(f'<text x="{pad - 5}" y="{pad + i * s + s / 2 + fs / 3}" font-size="{fs}" '
                   f'text-anchor="end" fill="#8B8FA3">{i + 1}</text>')

    if active_row is not None and 0 <= active_row < n:
        out.append(f'<rect x="{pad}" y="{pad + active_row * s}" width="{size}" height="{s}" '
                   f'fill="none" stroke="{ROW}" stroke-width="3"/>')
        for c, h in children:
            cx, cy = pad + c * s + s / 2, pad + active_row * s + s / 2
            if h is None:
                d = s * 0.22
                out.append(f'<path d="M{cx - d},{cy - d}L{cx + d},{cy + d}M{cx + d},{cy - d}L{cx - d},{cy + d}" '
                           f'stroke="{PRUNED}" stroke-width="3" stroke-linecap="round"/>')
            else:
                out.append(f'<circle cx="{cx}" cy="{cy}" r="{s * 0.3}" fill="{CHILD}" opacity=".85"/>')
                label = "∞" if math.isinf(h) else f"{h:g}"
                out.append(f'<text x="{cx}" y="{cy + s * 0.1}" font-size="{max(8, s // 3.6):.0f}" '
                           f'text-anchor="middle" fill="white" font-weight="700">{label}</text>')

    color = QUEEN_SOL if solution else QUEEN
    for r, c in qs:
        out.append(f'<text x="{pad + c * s + s / 2}" y="{pad + r * s + s * 0.74}" font-size="{s * 0.7:.0f}" '
                   f'text-anchor="middle" fill="{color}">♛</text>')

    out.append(f'<rect x="{pad}" y="{pad}" width="{size}" height="{size}" fill="none" '
               f'stroke="#9CA3AF" stroke-width="1"/></svg>')
    return "".join(out)
