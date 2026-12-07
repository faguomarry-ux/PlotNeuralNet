"""Typed TOML diagram specification with useful validation errors."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    title: str
    subtitle: str = ""
    column: float = 0
    row: float = 0
    width: float = 3.2
    height: float = 1.45
    badge: str = ""
    symbol: str = ""


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    label: str = ""
    style: str = "flow"
    route: str = "straight"


@dataclass(frozen=True)
class Group:
    title: str
    nodes: tuple[str, ...]
    style: str = "group"


@dataclass(frozen=True)
class Diagram:
    title: str
    subtitle: str = ""
    theme: str = "ocean"
    column_gap: float = 4.2
    row_gap: float = 2.55
    nodes: tuple[Node, ...] = field(default_factory=tuple)
    edges: tuple[Edge, ...] = field(default_factory=tuple)
    groups: tuple[Group, ...] = field(default_factory=tuple)


VALID_KINDS = {
    "domain", "samples", "network", "field", "operator", "loss",
    "parameter", "solver", "data", "note", "distribution", "transition",
}
VALID_EDGE_STYLES = {"flow", "physics", "data", "gradient", "feedback"}
VALID_ROUTES = {"straight", "bend-left", "bend-right", "orthogonal"}
VALID_THEMES = {"ocean", "sunset", "mono"}


def _required(table: dict, key: str, context: str):
    if key not in table:
        raise ValueError(f"{context}: missing required key '{key}'")
    return table[key]


def load_spec(path: str | Path) -> Diagram:
    """Load and validate a declarative TOML diagram."""
    source = Path(path)
    with source.open("rb") as handle:
        raw = tomllib.load(handle)

    meta = raw.get("diagram", {})
    theme = meta.get("theme", "ocean")
    if theme not in VALID_THEMES:
        raise ValueError(f"diagram.theme must be one of {sorted(VALID_THEMES)}, got '{theme}'")

    nodes: list[Node] = []
    seen: set[str] = set()
    for index, item in enumerate(raw.get("nodes", []), 1):
        context = f"nodes[{index}]"
        node_id = str(_required(item, "id", context))
        if node_id in seen:
            raise ValueError(f"{context}: duplicate id '{node_id}'")
        seen.add(node_id)
        kind = str(item.get("kind", "note"))
        if kind not in VALID_KINDS:
            raise ValueError(f"{context}.kind must be one of {sorted(VALID_KINDS)}")
        nodes.append(Node(
            id=node_id,
            kind=kind,
            title=str(_required(item, "title", context)),
            subtitle=str(item.get("subtitle", "")),
            column=float(item.get("column", 0)),
            row=float(item.get("row", 0)),
            width=float(item.get("width", 3.2)),
            height=float(item.get("height", 1.45)),
            badge=str(item.get("badge", "")),
            symbol=str(item.get("symbol", "")),
        ))

    if not nodes:
        raise ValueError("A diagram needs at least one [[nodes]] entry")

    edges: list[Edge] = []
    for index, item in enumerate(raw.get("edges", []), 1):
        context = f"edges[{index}]"
        source_id = str(_required(item, "from", context))
        target_id = str(_required(item, "to", context))
        unknown = {source_id, target_id} - seen
        if unknown:
            raise ValueError(f"{context}: unknown node id(s): {', '.join(sorted(unknown))}")
        style = str(item.get("style", "flow"))
        route = str(item.get("route", "straight"))
        if style not in VALID_EDGE_STYLES:
            raise ValueError(f"{context}.style must be one of {sorted(VALID_EDGE_STYLES)}")
        if route not in VALID_ROUTES:
            raise ValueError(f"{context}.route must be one of {sorted(VALID_ROUTES)}")
        edges.append(Edge(source_id, target_id, str(item.get("label", "")), style, route))

    groups: list[Group] = []
    for index, item in enumerate(raw.get("groups", []), 1):
        context = f"groups[{index}]"
        members = tuple(str(value) for value in _required(item, "nodes", context))
        unknown = set(members) - seen
        if unknown:
            raise ValueError(f"{context}: unknown node id(s): {', '.join(sorted(unknown))}")
        groups.append(Group(str(_required(item, "title", context)), members, str(item.get("style", "group"))))

    return Diagram(
        title=str(meta.get("title", source.stem.replace("_", " ").title())),
        subtitle=str(meta.get("subtitle", "")),
        theme=theme,
        column_gap=float(meta.get("column_gap", 4.2)),
        row_gap=float(meta.get("row_gap", 2.55)),
        nodes=tuple(nodes),
        edges=tuple(edges),
        groups=tuple(groups),
    )

