import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from plotneuralnet.cli import main
from plotneuralnet.spec import load_spec
from plotneuralnet.tikz import render_tex


ROOT = Path(__file__).resolve().parents[1]


class ModernSpecTests(unittest.TestCase):
    def test_model_templates_list_on_a_legacy_console(self):
        buffer = io.BytesIO()
        with io.TextIOWrapper(buffer, encoding="gbk") as console:
            with redirect_stdout(console):
                self.assertEqual(main(["list-templates"]), 0)
            console.flush()
            listing = buffer.getvalue().decode("gbk")
        for name in ("flow-matching", "diffusion-ddpm", "schrodinger-bridge"):
            self.assertIn(name, listing)

    def test_all_templates_render_complete_tikz(self):
        for source in (ROOT / "templates").glob("*.toml"):
            diagram = load_spec(source)
            tex = render_tex(diagram)
            self.assertIn(r"\begin{tikzpicture}", tex)
            self.assertIn(r"\end{document}", tex)
            for node in diagram.nodes:
                self.assertIn(f"({node.id})", tex)
                if node.symbol:
                    self.assertIn(f"${node.symbol}$", tex)

    def test_unknown_edge_node_is_rejected(self):
        content = """
[diagram]
title = "Broken"
[[nodes]]
id = "a"
title = "A"
[[edges]]
from = "a"
to = "missing"
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.toml"
            path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown node"):
                load_spec(path)


if __name__ == "__main__":
    unittest.main()
