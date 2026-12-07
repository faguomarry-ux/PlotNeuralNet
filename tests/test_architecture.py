import io
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest

from plotneuralnet import Architecture, Layer, from_onnx, from_torch, render_architecture
from plotneuralnet.cli import main


class ArchitectureTests(unittest.TestCase):
    def test_shared_input_forward_reference_and_literal_labels(self):
        graph = Architecture("example", (Layer("sum", "add", ("x", "h")),
                             Layer("h", "a_b%{c}", ("x",)), Layer("x", "input")))
        tex = render_architecture(graph, fragment=True)
        self.assertEqual(tex.count(r"\draw["), 3)
        self.assertNotIn(r"\documentclass", tex)
        self.assertIn(r"a\_b\%\{c\}", tex)
        self.assertEqual(tex, render_architecture(graph, fragment=True))

    def test_bad_graphs(self):
        for layers in [
            (Layer("a", "first", ("missing",)),),
            (Layer("a", "loop", ("a",)),),
            (Layer("a", "first"), Layer("a", "again")),
        ]:
            with self.subTest(layers=layers), self.assertRaises(ValueError):
                render_architecture(Architecture("example", layers))

    def test_external_python_project_without_framework(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "custom_arch_factory.py").write_text(
                "from plotneuralnet import Architecture, Layer\n"
                "def build(label): return Architecture(label, (Layer('x', label),))\n")
            dest = root / "fig" / "model.tex"
            with redirect_stdout(io.StringIO()):
                result = main(["architecture", "custom_arch_factory:build", "--project-root", tmp,
                               "--kwargs", '{"label":"A&B"}', "--fragment", "-o", str(dest)])
            self.assertEqual(result, 0)
            self.assertIn(r"A\&B", dest.read_text(encoding="utf-8"))


@unittest.skipUnless(find_spec("torch"), "requires torch")
class TorchImportTests(unittest.TestCase):
    def test_reused_module_has_separate_calls_and_residual_operands(self):
        from torch import nn

        class Shared(nn.Module):
            def __init__(self):
                super().__init__()
                self.proj = nn.Linear(4, 4)

            def forward(self, x):
                return x + self.proj(self.proj(x))

        graph = from_torch(Shared(), view="graph")
        nodes = {n.id: n for n in graph.layers}
        self.assertEqual(nodes["proj_1"].inputs, ("proj",))
        self.assertEqual(nodes["add"].inputs, ("x", "proj_1"))

    def test_dynamic_control_flow_is_explicitly_hierarchical(self):
        from torch import nn

        class Conditional(nn.Module):
            def __init__(self):
                super().__init__()
                self.path = nn.Sequential(nn.Linear(4, 4), nn.ReLU())

            def forward(self, x):
                return self.path(x) if x.sum() > 0 else x

        model = Conditional()
        graph = from_torch(model, depth=1)
        self.assertEqual(graph.view, "hierarchy")
        self.assertTrue(graph.diagnostic)
        self.assertEqual(len(graph.layers), 2)
        with self.assertRaisesRegex(ValueError, "FX could not trace"):
            from_torch(model, view="graph")


@unittest.skipUnless(find_spec("onnx"), "requires onnx")
class OnnxImportTests(unittest.TestCase):
    def test_multi_output_operator_and_external_input_to_branch(self):
        import onnx
        from onnx import TensorProto, helper

        def tensor(name, dtype=TensorProto.FLOAT):
            return helper.make_tensor_value_info(name, dtype, [])

        def branch(name, source):
            return helper.make_graph([helper.make_node("Identity", [source], [name])], name, [], [tensor(name)])

        graph = helper.make_graph([
            helper.make_node("If", ["flag"], ["z"], then_branch=branch("a", "x"),
                             else_branch=branch("b", "y")),
            helper.make_node("Dropout", ["z"], ["out", "mask"]),
        ], "branches", [tensor("flag", TensorProto.BOOL), tensor("x"), tensor("y")],
           [tensor("out"), tensor("mask", TensorProto.BOOL)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "net.onnx"
            onnx.save(helper.make_model(graph), path)
            imported = from_onnx(path)
        nodes = {n.id: n for n in imported.layers}
        self.assertEqual(set(nodes["op0"].inputs), {"in0", "in1", "in2"})
        self.assertEqual(nodes["out0"].inputs, ("op1",))
        self.assertEqual(nodes["out1"].inputs, ("op1",))
