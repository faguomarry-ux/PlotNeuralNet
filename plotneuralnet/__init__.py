"""Modern declarative interface for PlotNeuralNet."""

from .spec import Diagram, Edge, Group, Node, load_spec
from .tikz import render_tex

__all__ = ["Diagram", "Edge", "Group", "Node", "load_spec", "render_tex"]
__version__ = "2.0.0"

