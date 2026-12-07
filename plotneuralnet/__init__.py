"""Modern declarative interface for PlotNeuralNet."""

from .spec import Diagram, Edge, Group, Node, load_spec
from .tikz import render_tex
from .architecture import Architecture, Layer, render_architecture
from .model_import import from_onnx, from_torch

__all__ = ["Diagram", "Edge", "Group", "Node", "load_spec", "render_tex",
           "Architecture", "Layer", "render_architecture", "from_onnx", "from_torch"]
__version__ = "2.0.0"

