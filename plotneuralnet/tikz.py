"""Render modern scientific-ML diagrams as standalone TikZ documents."""

from __future__ import annotations

from .spec import Diagram, Edge, Node


THEMES = {
    "ocean": {
        "ink": "16324F", "muted": "627D98", "paper": "F7FAFC",
        "primary": "176B87", "secondary": "64CCC5", "accent": "FFB000",
        "physics": "7C3AED", "danger": "D1495B", "soft": "E6F4F1",
    },
    "sunset": {
        "ink": "3D2C2E", "muted": "816868", "paper": "FFF9F4",
        "primary": "C8553D", "secondary": "F28F3B", "accent": "2E86AB",
        "physics": "7B2CBF", "danger": "B23A48", "soft": "FDE9DF",
    },
    "mono": {
        "ink": "202124", "muted": "6B7280", "paper": "FFFFFF",
        "primary": "374151", "secondary": "9CA3AF", "accent": "111827",
        "physics": "4B5563", "danger": "1F2937", "soft": "F3F4F6",
    },
}


def _preamble(diagram: Diagram) -> str:
    colors = THEMES[diagram.theme]
    definitions = "\n".join(f"\\definecolor{{pnn{name}}}{{HTML}}{{{value}}}" for name, value in colors.items())
    return rf"""\documentclass[tikz,border=12pt]{{standalone}}
\usepackage{{amsmath,amssymb}}
\usepackage[T1]{{fontenc}}
\usepackage{{sourcesanspro}}
\usetikzlibrary{{arrows.meta,backgrounds,calc,fit,positioning,shadows.blur}}
{definitions}
\tikzset{{
  pnn/base/.style={{draw=pnnink!24, line width=.75pt, rounded corners=4pt,
    fill=white, text=pnnink, align=center, inner sep=7pt,
    blur shadow={{shadow opacity=.10,shadow blur steps=5}}}},
  pnn/domain/.style={{pnn/base, draw=pnnprimary!65, fill=pnnprimary!6}},
  pnn/samples/.style={{pnn/base, draw=pnnsecondary!80!black, fill=pnnsecondary!9}},
  pnn/network/.style={{pnn/base, draw=pnnprimary, fill=pnnprimary!10, line width=1pt}},
  pnn/field/.style={{pnn/base, draw=pnnaccent!80!black, fill=pnnaccent!9}},
  pnn/operator/.style={{pnn/base, draw=pnnphysics!75, fill=pnnphysics!7}},
  pnn/loss/.style={{pnn/base, draw=pnndanger!75, fill=pnndanger!7}},
  pnn/parameter/.style={{pnn/base, draw=pnnaccent!85!black, fill=pnnaccent!10}},
  pnn/solver/.style={{pnn/base, draw=pnnsecondary!80!black, fill=pnnsecondary!8}},
  pnn/data/.style={{pnn/base, draw=pnnprimary!60, fill=pnnprimary!5}},
  pnn/note/.style={{pnn/base, draw=pnnmuted!60, fill=pnnsoft}},
  pnn/distribution/.style={{pnn/base, draw=pnnprimary!75, fill=pnnprimary!6}},
  pnn/transition/.style={{pnn/base, draw=pnnphysics!75, fill=pnnphysics!7}},
  pnn/title/.style={{font=\sffamily\bfseries\Large, text=pnnink, align=left}},
  pnn/subtitle/.style={{font=\sffamily\small, text=pnnmuted, align=left}},
  pnn/group/.style={{rounded corners=7pt, draw=pnnmuted!35, dashed,
    fill=pnnsoft!40, inner sep=12pt}},
  pnn/group title/.style={{font=\bfseries\scriptsize, text=pnnmuted, fill=pnnpaper,
    inner xsep=4pt}},
  pnn/flow/.style={{-{{Latex[length=3.2mm,width=2.1mm]}}, draw=pnnink!72, line width=.9pt}},
  pnn/physics/.style={{-{{Latex[length=3.2mm,width=2.1mm]}}, draw=pnnphysics, line width=1pt}},
  pnn/data edge/.style={{-{{Latex[length=3.2mm,width=2.1mm]}}, draw=pnnprimary, line width=.9pt}},
  pnn/gradient/.style={{-{{Latex[length=3.2mm,width=2.1mm]}}, draw=pnndanger, densely dashed, line width=.9pt}},
  pnn/feedback/.style={{-{{Latex[length=3.2mm,width=2.1mm]}}, draw=pnnaccent!80!black, dashed, line width=.9pt}},
  pnn/edge label/.style={{font=\scriptsize, text=pnnmuted, fill=pnnpaper, inner sep=2pt}}
}}
\begin{{document}}
\begin{{tikzpicture}}[font=\sffamily, background rectangle/.style={{fill=pnnpaper}}, show background rectangle]
"""


def _node_content(node: Node) -> str:
    badge = rf"{{\tiny\bfseries\color{{pnnmuted}} [{node.badge}]}}\\[3pt]" if node.badge else ""
    icon = {
        "domain": r"$\Omega\!\times\![0,T]$",
        "samples": r"$\boldsymbol{\cdot}\;\boldsymbol{\cdot}\;\boldsymbol{\cdot}$",
        "network": r"$\mathcal{N}_{\theta}$",
        "field": r"$\widehat{\boldsymbol{q}}$",
        "operator": r"$\partial_t+\mathcal{N}[\,\cdot\,]$",
        "loss": r"$\mathcal{L}$",
        "parameter": r"$\boldsymbol{\lambda}$",
        "solver": r"$\circlearrowright$",
        "data": r"$\{\boldsymbol{x}_i,\boldsymbol{q}_i\}$",
        "note": r"$\star$",
        "distribution": r"$\mathcal{P}(\mathcal{X})$",
        "transition": r"$K_t$",
    }[node.kind]
    if node.symbol:
        icon = f"${node.symbol}$"
    subtitle = rf"\\[-1pt]{{\scriptsize\color{{pnnmuted}} {node.subtitle}}}" if node.subtitle else ""
    return rf"{badge}{{\color{{pnnprimary}}\large {icon}}}\\[3pt]{{\bfseries {node.title}}}{subtitle}"


def _render_node(node: Node, diagram: Diagram) -> str:
    x = node.column * diagram.column_gap
    y = -node.row * diagram.row_gap
    return (rf"\node[pnn/{node.kind}, minimum width={node.width:.2f}cm, "
            rf"minimum height={node.height:.2f}cm] ({node.id}) at ({x:.3f},{y:.3f}) "
            rf"{{{_node_content(node)}}};")


def _render_edge(edge: Edge) -> str:
    style = "data edge" if edge.style == "data" else edge.style
    options = {
        "straight": "--",
        "bend-left": "to[bend left=18]",
        "bend-right": "to[bend right=18]",
        "orthogonal": "-|",
    }[edge.route]
    label = rf" node[pnn/edge label,midway] {{{edge.label}}}" if edge.label else ""
    return rf"\draw[pnn/{style}] ({edge.source}) {options}{label} ({edge.target});"


def render_tex(diagram: Diagram) -> str:
    """Return a complete standalone TikZ document."""
    lines = [_preamble(diagram)]
    left = min(node.column * diagram.column_gap - node.width / 2 for node in diagram.nodes)
    top = max(-node.row * diagram.row_gap + node.height / 2 for node in diagram.nodes)
    title_y = top + (1.85 if diagram.groups else 1.25)
    lines.append(rf"\node[pnn/title,anchor=west] (diagram-title) at ({left:.3f},{title_y:.3f}) {{{diagram.title}}};")
    if diagram.subtitle:
        lines.append(rf"\node[pnn/subtitle,anchor=west] at (diagram-title.south west) [yshift=-3pt] {{{diagram.subtitle}}};")

    for node in diagram.nodes:
        lines.append(_render_node(node, diagram))

    if diagram.groups:
        group_labels: list[str] = []
        lines.append(r"\begin{scope}[on background layer]")
        for index, group in enumerate(diagram.groups, 1):
            members = " ".join(f"({member})" for member in group.nodes)
            lines.append(rf"\node[pnn/{group.style},fit={members}] (group-{index}) {{}};")
            group_labels.append(rf"\node[pnn/group title,anchor=south west,yshift=2pt] at (group-{index}.north west) {{{group.title}}};")
        lines.append(r"\end{scope}")
        lines.extend(group_labels)

    for edge in diagram.edges:
        lines.append(_render_edge(edge))

    lines.extend([r"\end{tikzpicture}", r"\end{document}", ""])
    return "\n".join(lines)
