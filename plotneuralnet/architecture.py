"""Framework-independent architecture DAG and its standalone / inline TikZ view."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from textwrap import wrap


@dataclass(frozen=True)
class Layer:
    """A call site (or a contained module). Inputs reference other layer IDs."""

    id: str
    label: str
    inputs: tuple[str, ...] = ()
    detail: str = ""
    role: str = "op"
    signature: str = ""


@dataclass(frozen=True)
class Architecture:
    title: str
    layers: tuple[Layer, ...]
    view: str = "dataflow"
    diagnostic: str = ""


_COLORS = {"op": "teal", "input": "blue", "output": "blue", "parameter": "violet"}
_ESCAPE = dict(zip("\\{}$&#%_^~", (
    r"\textbackslash{}", r"\{", r"\}", r"\$", r"\&", r"\#", r"\%",
    r"\_", r"\textasciicircum{}", r"\textasciitilde{}",
)))


def _tex(text: str) -> str:
    return "".join(_ESCAPE.get(ch, ch) for ch in " ".join(text.split()))


def _lines(text: str, width: int, limit: int, font: str = "") -> str:
    parts = wrap(text, width=width, max_lines=limit, placeholder="...")
    return r"\\".join("{" + font + _tex(part) + "}" for part in parts)


def render_architecture(graph: Architecture, *, fragment: bool = False) -> str:
    """Lay out a dependency DAG. Long edges use lanes outside the node columns."""
    if graph.view not in {"dataflow", "hierarchy"}:
        raise ValueError(f"Unknown architecture view: {graph.view}")
    by_id = {layer.id: layer for layer in graph.layers}
    if not by_id or len(by_id) != len(graph.layers) or "" in by_id:
        raise ValueError("An architecture needs non-empty, unique layer IDs")
    order = TopologicalSorter()
    for layer in graph.layers:
        if layer.role not in _COLORS:
            raise ValueError(f"{layer.id}: unknown role {layer.role}")
        unknown = set(layer.inputs) - by_id.keys()
        if unknown:
            raise ValueError(f"{layer.id}: unknown input(s): {sorted(unknown)}")
        order.add(layer.id, *layer.inputs)
    try:
        ordered = tuple(order.static_order())
    except CycleError as exc:
        raise ValueError("Architecture dependencies contain a cycle") from exc

    rows = defaultdict(list)
    depth = {}
    for key in ordered:
        rank = 1 + max((depth[parent] for parent in by_id[key].inputs), default=-1)
        depth[key] = rank
        rows[rank].append(key)

    names = {key: f"pnn{i}" for i, key in enumerate(ordered)}
    lines = [r"\begin{tikzpicture}[font=\sffamily\small,>=stealth,",
             r"pnnbox/.style={rounded corners=2pt,align=center,inner sep=3pt,minimum width=4.35cm,minimum height=1.34cm}]"]
    caption = "Module hierarchy (containment)" if graph.view == "hierarchy" else "Data dependencies"
    lines.append(rf"\node[align=center] at (0,1.6) {{\bfseries {_tex(graph.title)}\\\scriptsize {caption}}};")
    if graph.diagnostic:
        lines.insert(0, "% " + " ".join(graph.diagnostic.splitlines()).replace("^", "[caret]"))

    for rank, keys in rows.items():
        for i, key in enumerate(keys):
            layer = by_id[key]
            info = f"{layer.id}: {layer.label} | {layer.detail} | inputs={layer.inputs!r}"
            if layer.signature:
                info += " | " + layer.signature
            lines.append("% " + " ".join(info.splitlines()).replace("^", "[caret]"))
            x = (i - (len(keys) - 1) / 2) * 5.1
            color = _COLORS[layer.role]
            label = _lines(layer.label, 22, 2)
            if layer.detail:
                label += r"\\[-1pt]" + _lines(layer.detail, 29, 2, r"\scriptsize ")
            lines.append(rf"\node[pnnbox,draw={color}!70!black,fill={color}!6] "
                         rf"({names[key]}) at ({x:.2f},{-rank * 2.25:.2f}) {{{label}}};")

    outside = (max(map(len, rows.values())) - 1) * 2.55 + 2.7
    lane_ends: list[int] = []
    style = "dashed,->" if graph.view == "hierarchy" else "->"
    for key in ordered:
        for parent in dict.fromkeys(by_id[key].inputs):
            start, end = names[parent], names[key]
            if depth[key] == depth[parent] + 1:
                path = f"({start}.south) -- ({end}.north)"
            else:
                lane = next((i for i, last in enumerate(lane_ends) if last < depth[parent]), len(lane_ends))
                if lane == len(lane_ends):
                    lane_ends.append(depth[key])
                else:
                    lane_ends[lane] = depth[key]
                x = outside + .35 * lane
                y1, y2 = -2.25 * depth[parent] - .94, -2.25 * depth[key] + .94
                path = (f"({start}.south) |- ({x:.2f},{y1:.2f}) -- ({x:.2f},{y2:.2f}) "
                        f"-| ({end}.north)")
            lines.append(rf"\draw[{style},draw=black!68] {path};")
    lines.append(r"\end{tikzpicture}")
    if not fragment:
        lines = [r"\documentclass[tikz,border=8pt]{standalone}", r"\usepackage{iftex}",
                 r"\ifXeTeX\usepackage[UTF8,fontset=fandol]{ctex}\fi",
                 r"\begin{document}", *lines, r"\end{document}"]
    return "\n".join(lines) + "\n"
