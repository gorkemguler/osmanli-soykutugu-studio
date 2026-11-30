"""Dynamic SVG pedigree chart generator for any e-Devlet Alt-Üst Soy Bilgisi tree.

Automatically lays out paternal (Baba Tarafı) or maternal (Anne Tarafı) lineages
with zero node overlaps, crisp orthogonal connectors, interactive data-sira attributes,
and optional BOA archival extension cards.
"""

from __future__ import annotations

import html as html_lib
from typing import Literal

from .models import DossierProject, PersonRow
from .text_utils import tr_title


def _esc(text: str) -> str:
    return html_lib.escape(str(text or ""))


def _truncate(text: str, max_len: int) -> str:
    text = str(text or "").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def build_side_svg(
    project: DossierProject,
    side: Literal["paternal", "maternal"] = "paternal",
) -> str:
    """Render a publication-grade left-to-right SVG pedigree for paternal or maternal ancestors."""
    rows = project.rows
    by_path: dict[str, PersonRow] = {}
    for r in rows:
        by_path[r.lineage_path] = r

    subject = by_path.get("") or (rows[-1] if rows else None)
    root_key = "B" if side == "paternal" else "A"
    parent_row = by_path.get(root_key)
    archival_notes = (
        project.paternal_archival_notes if side == "paternal" else project.maternal_archival_notes
    )

    # Collect all nodes belonging to this side (depth >= 1 from parent_row)
    side_nodes: list[PersonRow] = [
        r for r in rows if r.lineage_path == root_key or r.lineage_path.startswith(f"{root_key}-")
    ]
    if not side_nodes and not subject:
        return (
            '<svg viewBox="0 0 920 140" width="100%" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="2" y="2" width="916" height="136" fill="#FCF9F4" stroke="#DFD3BE" rx="8"/>'
            '<text x="460" y="75" text-anchor="middle" font-family="Georgia, serif" font-size="14" fill="#7A1E2B">'
            'Henüz soy ağacı verisi yüklenmedi.</text></svg>'
        )

    # Build explicit tree structure starting from parent_row (gen 2) up to max_gen
    max_gen = max((r.generation for r in side_nodes), default=2)
    visible_max_gen = min(max_gen, 7)

    # Leaf-order layout: assign vertical slot to every leaf in recursive DFS order (B above A)
    tree_children: dict[str, list[str]] = {}
    for r in side_nodes:
        p = r.lineage_path
        kids = []
        if f"{p}-B" in by_path and by_path[f"{p}-B"].generation <= visible_max_gen:
            kids.append(f"{p}-B")
        if f"{p}-A" in by_path and by_path[f"{p}-A"].generation <= visible_max_gen:
            kids.append(f"{p}-A")
        tree_children[p] = kids

    # If archival notes exist for leaf paths, we add a green BOA column at the right
    has_boa_col = bool(archival_notes)

    # Compute recursive Y-centers in slot units
    slot_y: dict[str, float] = {}
    leaf_counter = [0]

    def assign_slots(path: str) -> float:
        kids = tree_children.get(path, [])
        if not kids:
            y = float(leaf_counter[0])
            leaf_counter[0] += 1
            slot_y[path] = y
            return y
        ys = [assign_slots(k) for k in kids]
        mid = sum(ys) / len(ys)
        slot_y[path] = mid
        return mid

    if parent_row:
        assign_slots(root_key)
    else:
        # Fallback if gen 2 missing: lay out all side_nodes linearly
        for idx, r in enumerate(sorted(side_nodes, key=lambda x: (x.generation, x.sira))):
            slot_y[r.lineage_path] = float(idx)
            leaf_counter[0] = idx + 1

    num_leaves = max(leaf_counter[0], 3)

    # Geometry calculations
    top_pad = 36
    bottom_pad = 16
    box_h = 46 if num_leaves <= 8 else (40 if num_leaves <= 12 else 35)
    row_gap = 10 if num_leaves <= 8 else (8 if num_leaves <= 12 else 6)
    row_pitch = box_h + row_gap
    total_h = max(250, top_pad + num_leaves * row_pitch + bottom_pad)

    # Columns: Col 0 = Self + Gen2 (stacked vertically), then Gen 3 .. visible_max_gen, then optional BOA col
    num_tree_cols = max(1, visible_max_gen - 2)  # gens 3..visible_max_gen
    total_cols = 1 + num_tree_cols + (1 if has_boa_col else 0)
    total_w = 940
    left_pad = 14
    right_pad = 14
    col_gap = 18
    avail_w = total_w - left_pad - right_pad - col_gap * (total_cols - 1)
    box_w = min(150, max(112, avail_w / total_cols))
    actual_w = left_pad + right_pad + total_cols * box_w + (total_cols - 1) * col_gap

    def col_x(gen: int) -> float:
        if gen <= 2:
            return left_pad
        idx = gen - 2  # gen 3 -> col 1
        return left_pad + idx * (box_w + col_gap)

    boa_x = left_pad + (total_cols - 1) * (box_w + col_gap)

    def y_px(slot: float) -> float:
        return top_pad + slot * row_pitch

    # Find oldest birth year for highlighting
    birth_years = [r.birth_year for r in side_nodes if r.birth_year is not None]
    oldest_year = min(birth_years) if birth_years else None

    parts: list[str] = [
        f'<svg viewBox="0 0 {actual_w:.0f} {total_h:.0f}" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'style="display:block;" class="pedigree-svg" data-side="{side}">',
        """  <defs>
    <style>
      .p-bg { fill: #FCF9F4; stroke: #DFD3BE; stroke-width: 1; rx: 8; }
      .p-ln { stroke: #A38F7A; stroke-width: 1.3; fill: none; }
      .p-ln-hi { stroke: #7A1E2B; stroke-width: 1.75; fill: none; }
      .p-ln-boa { stroke: #1B6B46; stroke-width: 1.35; stroke-dasharray: 4 3; fill: none; }
      .p-hdr { font-family: -apple-system, Helvetica, Arial, sans-serif; font-size: 8.2px; font-weight: 700; fill: #7A1E2B; letter-spacing: 0.65px; }
      .p-nd { fill: #FFFFFF; stroke: #C9B9A3; stroke-width: 1; rx: 5; cursor: pointer; }
      .p-nd:hover { stroke: #7A1E2B; stroke-width: 1.6; }
      .p-nd-self { fill: #5B1521; stroke: #D4AF6A; stroke-width: 1.5; rx: 6; cursor: pointer; }
      .p-nd-hi { fill: #FBF5E8; stroke: #B48A3E; stroke-width: 1.35; rx: 5; cursor: pointer; }
      .p-nd-old { fill: #FBF1F2; stroke: #7A1E2B; stroke-width: 1.5; rx: 5; cursor: pointer; }
      .p-nd-boa { fill: #EBF7F1; stroke: #1B6B46; stroke-width: 1.35; rx: 5; }
      .p-nm { font-family: Georgia, serif; font-size: 8.6px; font-weight: 700; fill: #24201C; pointer-events: none; }
      .p-nm-w { font-family: Georgia, serif; font-size: 9px; font-weight: 700; fill: #FFFFFF; pointer-events: none; }
      .p-nm-r { font-family: Georgia, serif; font-size: 8.6px; font-weight: 700; fill: #7A1E2B; pointer-events: none; }
      .p-nm-g { font-family: Georgia, serif; font-size: 8.2px; font-weight: 700; fill: #155537; pointer-events: none; }
      .p-dt { font-family: -apple-system, Helvetica, Arial, sans-serif; font-size: 7px; fill: #5F564E; pointer-events: none; }
      .p-dt-w { font-family: -apple-system, Helvetica, Arial, sans-serif; font-size: 7.1px; fill: #F0DFC2; pointer-events: none; }
      .p-dt-g { font-family: -apple-system, Helvetica, Arial, sans-serif; font-size: 6.9px; fill: #1B6B46; pointer-events: none; }
    </style>
  </defs>""",
        f'  <rect x="2" y="2" width="{actual_w - 4:.0f}" height="{total_h - 4:.0f}" class="p-bg"/>',
    ]

    # Column headers
    parts.append(f'  <text x="{col_x(1) + 2:.1f}" y="22" class="p-hdr">1.–2. KUŞAK</text>')
    for g in range(3, visible_max_gen + 1):
        parts.append(f'  <text x="{col_x(g) + 2:.1f}" y="22" class="p-hdr">{g}. KUŞAK</text>')
    if has_boa_col:
        parts.append(f'  <text x="{boa_x + 2:.1f}" y="22" class="p-hdr" style="fill:#1B6B46;">BOA ARŞİV İZİ</text>')

    # Position of parent (gen 2) and subject (gen 1)
    parent_y = y_px(slot_y.get(root_key, num_leaves / 2.0))
    # Place subject cleanly above parent_y if space allows, otherwise side-shifted or above
    self_y = max(top_pad, parent_y - box_h - 14)
    if abs(self_y - parent_y) < box_h + 6:
        parent_y = self_y + box_h + 14

    # Draw connectors first (under nodes)
    if subject and parent_row:
        cx = col_x(1) + box_w * 0.5
        parts.append(f'  <path d="M {cx:.1f} {self_y + box_h:.1f} L {cx:.1f} {parent_y:.1f}" class="p-ln-hi"/>')

    for p_path, kids in tree_children.items():
        if not kids or p_path not in by_path:
            continue
        p_row = by_path[p_path]
        px = col_x(p_row.generation) + box_w
        py = (parent_y if p_path == root_key else y_px(slot_y[p_path])) + box_h / 2.0
        mid_x = px + col_gap * 0.5
        for k_path in kids:
            k_row = by_path[k_path]
            kx = col_x(k_row.generation)
            ky = y_px(slot_y[k_path]) + box_h / 2.0
            cls = "p-ln-hi" if p_path == root_key else "p-ln"
            parts.append(f'  <path d="M {px:.1f} {py:.1f} L {mid_x:.1f} {py:.1f} L {mid_x:.1f} {ky:.1f} L {kx:.1f} {ky:.1f}" class="{cls}"/>')

    # Draw BOA archival connectors & cards
    if has_boa_col:
        used_boa_y: list[float] = []
        for path_key, note_text in archival_notes.items():
            anchor = by_path.get(path_key)
            if not anchor or path_key not in slot_y:
                continue
            ax = col_x(anchor.generation) + box_w
            ay = y_px(slot_y[path_key]) + box_h / 2.0
            by = y_px(slot_y[path_key])
            # Avoid vertical overlap among BOA cards
            for uy in used_boa_y:
                if abs(by - uy) < box_h + 4:
                    by = uy + box_h + 6
            used_boa_y.append(by)
            by_mid = by + box_h / 2.0
            mid_x = boa_x - col_gap * 0.45
            parts.append(f'  <path d="M {ax:.1f} {ay:.1f} L {mid_x:.1f} {ay:.1f} L {mid_x:.1f} {by_mid:.1f} L {boa_x:.1f} {by_mid:.1f}" class="p-ln-boa"/>')

            lines = [ln.strip() for ln in note_text.split("|") if ln.strip()]
            head = _truncate(lines[0] if lines else "BOA Kaydı", 22)
            sub1 = _truncate(lines[1] if len(lines) > 1 else "", 26)
            sub2 = _truncate(lines[2] if len(lines) > 2 else "", 26)
            parts.append(f'  <rect x="{boa_x:.1f}" y="{by:.1f}" width="{box_w:.1f}" height="{box_h:.1f}" class="p-nd-boa"/>')
            parts.append(f'  <text x="{boa_x + 6:.1f}" y="{by + 13:.1f}" class="p-nm-g">{_esc(head)}</text>')
            if sub1:
                parts.append(f'  <text x="{boa_x + 6:.1f}" y="{by + 24:.1f}" class="p-dt-g">{_esc(sub1)}</text>')
            if sub2 and box_h >= 38:
                parts.append(f'  <text x="{boa_x + 6:.1f}" y="{by + 34:.1f}" class="p-dt-g">{_esc(sub2)}</text>')

    # Helper to draw a person card
    def render_node(row: PersonRow, x: float, y: float, style: str = "normal") -> None:
        cls = {
            "self": "p-nd-self",
            "parent": "p-nd-hi",
            "oldest": "p-nd-old",
            "normal": "p-nd",
        }[style]
        nm_cls = "p-nm-w" if style == "self" else ("p-nm-r" if style == "oldest" else "p-nm")
        dt_cls = "p-dt-w" if style == "self" else "p-dt"

        max_chars = max(16, int(box_w / 6.2))
        name_txt = _truncate(row.full_name, max_chars)
        yr = str(row.birth_year) if row.birth_year else row.dogum_tarihi
        place = tr_title(row.dogum_yeri) if row.dogum_yeri not in {"-", ""} else ""
        line1 = _truncate(f"{yr} · {place}" if place else yr, max_chars + 4)
        line2 = _truncate(f"b. {tr_title(row.baba)} · {row.chb}" if row.chb != "-" else f"b. {tr_title(row.baba)}", max_chars + 4)

        parts.append(
            f'  <g class="pedigree-node" data-sira="{row.sira}" data-name="{_esc(row.full_name)}">'
        )
        parts.append(f'    <rect x="{x:.1f}" y="{y:.1f}" width="{box_w:.1f}" height="{box_h:.1f}" class="{cls}"/>')
        parts.append(f'    <text x="{x + 6:.1f}" y="{y + 13:.1f}" class="{nm_cls}">{_esc(name_txt)}</text>')
        parts.append(f'    <text x="{x + 6:.1f}" y="{y + 24:.1f}" class="{dt_cls}">{_esc(line1)}</text>')
        if box_h >= 38:
            parts.append(f'    <text x="{x + 6:.1f}" y="{y + 34:.1f}" class="{dt_cls}">{_esc(line2)}</text>')
        parts.append("  </g>")

    if subject:
        render_node(subject, col_x(1), self_y, style="self")
    if parent_row:
        render_node(parent_row, col_x(2), parent_y, style="parent")

    for r in side_nodes:
        if r.lineage_path == root_key or r.generation > visible_max_gen:
            continue
        if r.lineage_path not in slot_y:
            continue
        style = "oldest" if (oldest_year is not None and r.birth_year == oldest_year) else "normal"
        render_node(r, col_x(r.generation), y_px(slot_y[r.lineage_path]), style=style)

    parts.append("</svg>")
    return "\n".join(parts)
