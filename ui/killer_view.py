"""SVG rendering of a Killer Sudoku board (puzzle, solution or one CSP step)."""

from __future__ import annotations

from collections.abc import Iterable

from ai_solver.killer_sudoku.model import KillerPuzzle, bits, rc

PALETTE = ["#FDE68A", "#BFDBFE", "#BBF7D0", "#FBCFE8", "#DDD6FE", "#FED7AA", "#A5F3FC"]
GIVEN, VALUE, CAND, REMOVED = "#111827", "#2563EB", "#6B7280", "#DC2626"


def cage_colors(p: KillerPuzzle) -> list[int]:
    """Greedy colouring so that orthogonally adjacent cages get different colours."""
    owner = p.cage_of()
    adj: list[set[int]] = [set() for _ in p.cages]
    for i in range(81):
        r, c = rc(i)
        for j in ((9 * r + c + 1) if c < 8 else None, (9 * (r + 1) + c) if r < 8 else None):
            if j is not None and owner[i] is not None and owner[j] is not None and owner[i] != owner[j]:
                adj[owner[i]].add(owner[j])
                adj[owner[j]].add(owner[i])
    colors = [-1] * len(p.cages)
    for k in sorted(range(len(p.cages)), key=lambda k: -len(adj[k])):
        used = {colors[n] for n in adj[k]}
        colors[k] = next(x for x in range(len(PALETTE) * 3) if x not in used) % len(PALETTE)
    return colors


def board_svg(
    p: KillerPuzzle,
    grid: Iterable[int] | None = None,
    *,
    domains: Iterable[int] | None = None,
    selected: set[int] | None = None,
    focus: int | None = None,
    focus_kind: str = "select",
    removed: Iterable[tuple[int, int]] = (),
    cage_numbers: bool = False,
    size: int = 468,
) -> str:
    """grid: values (0 = empty); domains: candidate masks shown in empty cells;
    selected: cells highlighted while building a cage; focus: cell of the current
    step (``select``/``assign``/``wipeout``/``backtrack``); removed: (cell, value)
    eliminated in this step (shown in red)."""
    s = size / 9
    pad = 2
    grid = list(grid) if grid is not None else [0] * 81
    doms = list(domains) if domains is not None else None
    selected = selected or set()
    removed_map: dict[int, set[int]] = {}
    for i, v in removed:
        removed_map.setdefault(i, set()).add(v)
    owner = p.cage_of()
    colors = cage_colors(p)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size + 2 * pad} {size + 2 * pad}" '
           f'width="100%" style="max-width:{size + 2 * pad}px;font-family:sans-serif;background:white">']

    focus_fill = {"select": "#FEF08A", "assign": "#BBF7D0", "wipeout": "#FECACA", "backtrack": "#FECACA",
                  "solution": "#BBF7D0"}
    for i in range(81):
        r, c = rc(i)
        x, y = pad + c * s, pad + r * s
        fill = "white" if owner[i] is None else PALETTE[colors[owner[i]]]
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{fill}" fill-opacity=".55"/>')
        if i == focus:
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" '
                       f'fill="{focus_fill.get(focus_kind, "#FEF08A")}"/>')
        if i in selected:
            out.append(f'<rect x="{x + 3:.1f}" y="{y + 3:.1f}" width="{s - 6:.1f}" height="{s - 6:.1f}" '
                       f'fill="#4F46E5" fill-opacity=".25" stroke="#4F46E5" stroke-width="2.5"/>')

    # dashed cage outlines (inset), drawn on edges between different cages
    ins = 4
    for i in range(81):
        if owner[i] is None:
            continue
        r, c = rc(i)
        x0, y0, x1, y1 = pad + c * s + ins, pad + r * s + ins, pad + (c + 1) * s - ins, pad + (r + 1) * s - ins
        same = lambda rr, cc: 0 <= rr < 9 and 0 <= cc < 9 and owner[9 * rr + cc] == owner[i]
        segs = []
        if not same(r - 1, c):
            segs.append((x0 - (0 if not same(r, c - 1) else ins), y0, x1 + (0 if not same(r, c + 1) else ins), y0))
        if not same(r + 1, c):
            segs.append((x0 - (0 if not same(r, c - 1) else ins), y1, x1 + (0 if not same(r, c + 1) else ins), y1))
        if not same(r, c - 1):
            segs.append((x0, y0 - (0 if not same(r - 1, c) else ins), x0, y1 + (0 if not same(r + 1, c) else ins)))
        if not same(r, c + 1):
            segs.append((x1, y0 - (0 if not same(r - 1, c) else ins), x1, y1 + (0 if not same(r + 1, c) else ins)))
        for a, b, cc, d in segs:
            out.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{cc:.1f}" y2="{d:.1f}" stroke="#374151" '
                       f'stroke-width="1.2" stroke-dasharray="3 2"/>')

    # grid lines
    for k in range(10):
        w = 2.6 if k % 3 == 0 else 0.8
        out.append(f'<line x1="{pad}" y1="{pad + k * s:.1f}" x2="{pad + size}" y2="{pad + k * s:.1f}" '
                   f'stroke="#1F2937" stroke-width="{w}"/>')
        out.append(f'<line x1="{pad + k * s:.1f}" y1="{pad}" x2="{pad + k * s:.1f}" y2="{pad + size}" '
                   f'stroke="#1F2937" stroke-width="{w}"/>')

    # cage sums
    for k, cage in enumerate(p.cages):
        r, c = rc(cage.anchor)
        label = f"{cage.total}" + (f" ·K{k + 1}" if cage_numbers else "")
        out.append(f'<text x="{pad + c * s + ins + 1:.1f}" y="{pad + r * s + ins + s * 0.2:.1f}" '
                   f'font-size="{s * 0.21:.1f}" font-weight="700" fill="#111827">{label}</text>')

    # values and candidates
    for i in range(81):
        r, c = rc(i)
        x, y = pad + c * s, pad + r * s
        v = grid[i]
        if v:
            color = GIVEN if i in p.givens else VALUE
            weight = "800" if i in p.givens else "600"
            out.append(f'<text x="{x + s / 2:.1f}" y="{y + s * 0.7:.1f}" font-size="{s * 0.52:.1f}" '
                       f'text-anchor="middle" font-weight="{weight}" fill="{color}">{v}</text>')
        elif doms is not None:
            gone = removed_map.get(i, set())
            for w in range(1, 10):
                present = doms[i] >> w & 1
                if not present and w not in gone:
                    continue
                cx = x + s * (0.30 + 0.21 * ((w - 1) % 3))
                cy = y + s * (0.53 + 0.18 * ((w - 1) // 3))
                fill = REMOVED if w in gone else CAND
                out.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="{s * 0.17:.1f}" text-anchor="middle" '
                           f'fill="{fill}" font-weight="{700 if w in gone else 400}">{w}</text>')
                if w in gone:   # strike-through drawn explicitly (SVG text-decoration is unreliable)
                    out.append(f'<line x1="{cx - s * 0.08:.1f}" y1="{cy - s * 0.06:.1f}" x2="{cx + s * 0.08:.1f}" '
                               f'y2="{cy - s * 0.06:.1f}" stroke="{REMOVED}" stroke-width="1.4"/>')
    out.append("</svg>")
    return "".join(out)


def domain_text(mask: int) -> str:
    return "{" + ", ".join(map(str, bits(mask))) + "}"
