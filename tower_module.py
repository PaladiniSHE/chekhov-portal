from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class TowerSpec:
    canvas_width: int = 800
    canvas_height: int = 600
    center_x: int = 400
    ground_y: int = 540
    height: int = 420
    base_width: int = 220
    top_width: int = 70
    segment_count: int = 9
    leg_color: str = "#4f4f4f"
    brace_color: str = "#6a6a6a"
    equipment_color: str = "#2f3d4a"
    label_color: str = "#2e2e2e"


@dataclass(frozen=True)
class EquipmentSpec:
    kind: str
    y_ratio: float
    side: str = "right"
    label: Optional[str] = None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _tower_edges_at(spec: TowerSpec, ratio: float) -> tuple[float, float, float]:
    ratio = _clamp(ratio, 0.0, 1.0)
    width = spec.base_width - (spec.base_width - spec.top_width) * ratio
    left = spec.center_x - width / 2
    right = spec.center_x + width / 2
    y = spec.ground_y - spec.height * ratio
    return left, right, y


def _svg_header(spec: TowerSpec) -> list[str]:
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{spec.canvas_width}" height="{spec.canvas_height}" '
            f'viewBox="0 0 {spec.canvas_width} {spec.canvas_height}">'
        ),
        f'<rect width="{spec.canvas_width}" height="{spec.canvas_height}" fill="#f4f7fb"/>',
    ]


def _svg_footer() -> list[str]:
    return ["</svg>"]


def _draw_tower(spec: TowerSpec, lines: list[str]) -> None:
    base_left, base_right, _ = _tower_edges_at(spec, 0.0)
    top_left, top_right, top_y = _tower_edges_at(spec, 1.0)

    lines.append(
        f'<line x1="{base_left:.1f}" y1="{spec.ground_y}" '
        f'x2="{top_left:.1f}" y2="{top_y:.1f}" '
        f'stroke="{spec.leg_color}" stroke-width="4"/>'
    )
    lines.append(
        f'<line x1="{base_right:.1f}" y1="{spec.ground_y}" '
        f'x2="{top_right:.1f}" y2="{top_y:.1f}" '
        f'stroke="{spec.leg_color}" stroke-width="4"/>'
    )

    for i in range(spec.segment_count + 1):
        ratio = i / spec.segment_count
        left, right, y = _tower_edges_at(spec, ratio)
        lines.append(
            f'<line x1="{left:.1f}" y1="{y:.1f}" '
            f'x2="{right:.1f}" y2="{y:.1f}" '
            f'stroke="{spec.brace_color}" stroke-width="2"/>'
        )

        if i < spec.segment_count:
            next_ratio = (i + 1) / spec.segment_count
            next_left, next_right, next_y = _tower_edges_at(spec, next_ratio)
            if i % 2 == 0:
                x1, y1, x2, y2 = left, y, next_right, next_y
            else:
                x1, y1, x2, y2 = right, y, next_left, next_y
            lines.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" '
                f'x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{spec.brace_color}" stroke-width="1.6"/>'
            )

    platform_ratio = 0.88
    platform_left, platform_right, platform_y = _tower_edges_at(spec, platform_ratio)
    lines.append(
        f'<line x1="{platform_left:.1f}" y1="{platform_y:.1f}" '
        f'x2="{platform_right:.1f}" y2="{platform_y:.1f}" '
        f'stroke="{spec.leg_color}" stroke-width="5"/>'
    )

    lines.append(
        f'<line x1="0" y1="{spec.ground_y}" x2="{spec.canvas_width}" '
        f'y2="{spec.ground_y}" stroke="#c7c7c7" stroke-width="2"/>'
    )


def _draw_label(
    lines: list[str],
    text: str,
    x: float,
    y: float,
    align: str,
    color: str,
) -> None:
    anchor = "middle"
    if align == "left":
        anchor = "end"
    elif align == "right":
        anchor = "start"
    lines.append(
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="12" '
        f'text-anchor="{anchor}" fill="{color}">{text}</text>'
    )


def _draw_antenna(
    lines: list[str],
    spec: TowerSpec,
    attach_x: float,
    anchor_x: float,
    y: float,
    align: str,
    label: Optional[str],
) -> None:
    width = 14
    height = 70
    rect_x = anchor_x - width if align == "left" else anchor_x
    if align == "center":
        rect_x = anchor_x - width / 2
    rect_y = y - height
    lines.append(
        f'<rect x="{rect_x:.1f}" y="{rect_y:.1f}" '
        f'width="{width}" height="{height}" '
        f'fill="{spec.equipment_color}" rx="2"/>'
    )
    for i in range(1, 5):
        bar_y = rect_y + i * (height / 5)
        lines.append(
            f'<line x1="{rect_x - 4:.1f}" y1="{bar_y:.1f}" '
            f'x2="{rect_x + width + 4:.1f}" y2="{bar_y:.1f}" '
            f'stroke="{spec.equipment_color}" stroke-width="1"/>'
        )
    lines.append(
        f'<line x1="{attach_x:.1f}" y1="{y:.1f}" '
        f'x2="{anchor_x:.1f}" y2="{y:.1f}" '
        f'stroke="{spec.equipment_color}" stroke-width="2"/>'
    )
    if label:
        text_x = rect_x - 6 if align == "left" else rect_x + width + 6
        if align == "center":
            text_x = rect_x + width / 2
        _draw_label(lines, label, text_x, rect_y - 6, align, spec.label_color)


def _draw_dish(
    lines: list[str],
    spec: TowerSpec,
    attach_x: float,
    anchor_x: float,
    y: float,
    align: str,
    label: Optional[str],
) -> None:
    radius = 18
    center_x = anchor_x - radius if align == "left" else anchor_x + radius
    if align == "center":
        center_x = anchor_x
    center_y = y - radius
    lines.append(
        f'<circle cx="{center_x:.1f}" cy="{center_y:.1f}" '
        f'r="{radius}" fill="none" stroke="{spec.equipment_color}" '
        f'stroke-width="3"/>'
    )
    lines.append(
        f'<line x1="{attach_x:.1f}" y1="{y:.1f}" '
        f'x2="{center_x:.1f}" y2="{center_y:.1f}" '
        f'stroke="{spec.equipment_color}" stroke-width="2"/>'
    )
    lines.append(
        f'<circle cx="{center_x:.1f}" cy="{center_y:.1f}" r="3" '
        f'fill="{spec.equipment_color}"/>'
    )
    if label:
        text_x = center_x - radius - 6 if align == "left" else center_x + radius + 6
        if align == "center":
            text_x = center_x
        _draw_label(lines, label, text_x, center_y - radius - 6, align, spec.label_color)


def _draw_box(
    lines: list[str],
    spec: TowerSpec,
    attach_x: float,
    anchor_x: float,
    y: float,
    align: str,
    label: Optional[str],
) -> None:
    width = 44
    height = 28
    rect_x = anchor_x - width if align == "left" else anchor_x
    if align == "center":
        rect_x = anchor_x - width / 2
    rect_y = y - height
    lines.append(
        f'<rect x="{rect_x:.1f}" y="{rect_y:.1f}" '
        f'width="{width}" height="{height}" '
        f'fill="#f0f3f6" stroke="{spec.equipment_color}" stroke-width="2" '
        f'rx="3"/>'
    )
    lines.append(
        f'<line x1="{attach_x:.1f}" y1="{y:.1f}" '
        f'x2="{anchor_x:.1f}" y2="{y:.1f}" '
        f'stroke="{spec.equipment_color}" stroke-width="2"/>'
    )
    if label:
        text_x = rect_x - 6 if align == "left" else rect_x + width + 6
        if align == "center":
            text_x = rect_x + width / 2
        _draw_label(lines, label, text_x, rect_y - 6, align, spec.label_color)


def _draw_equipment(spec: TowerSpec, equipment: EquipmentSpec, lines: list[str]) -> None:
    side = equipment.side.lower()
    if side not in {"left", "right", "center"}:
        side = "right"

    left, right, y = _tower_edges_at(spec, equipment.y_ratio)
    margin = 12
    if side == "left":
        anchor_x = left - margin
        attach_x = left
        align = "left"
    elif side == "center":
        anchor_x = (left + right) / 2
        attach_x = anchor_x
        align = "center"
    else:
        anchor_x = right + margin
        attach_x = right
        align = "right"

    kind = equipment.kind.lower()
    if kind == "antenna":
        _draw_antenna(lines, spec, attach_x, anchor_x, y, align, equipment.label)
    elif kind == "dish":
        _draw_dish(lines, spec, attach_x, anchor_x, y, align, equipment.label)
    else:
        _draw_box(lines, spec, attach_x, anchor_x, y, align, equipment.label)


def render_tower_svg(spec: TowerSpec, equipment: Iterable[EquipmentSpec]) -> str:
    lines = _svg_header(spec)
    _draw_tower(spec, lines)
    for item in equipment:
        _draw_equipment(spec, item, lines)
    lines.extend(_svg_footer())
    return "\n".join(lines)


def default_equipment() -> list[EquipmentSpec]:
    return [
        EquipmentSpec(kind="antenna", y_ratio=0.85, side="right", label="LTE"),
        EquipmentSpec(kind="antenna", y_ratio=0.72, side="left", label="5G"),
        EquipmentSpec(kind="dish", y_ratio=0.6, side="right", label="Microwave"),
        EquipmentSpec(kind="box", y_ratio=0.45, side="left", label="Radio"),
        EquipmentSpec(kind="box", y_ratio=0.3, side="right", label="Power"),
    ]


def write_svg(path: Path, svg: str) -> None:
    path.write_text(svg, encoding="utf-8")


def main() -> None:
    output_path = Path("tower.svg")
    spec = TowerSpec()
    svg = render_tower_svg(spec, default_equipment())
    write_svg(output_path, svg)


if __name__ == "__main__":
    main()
