import tempfile
import unittest
from pathlib import Path

from plotneuralnet.spec import load_spec
from plotneuralnet.tikz import render_tex


ROOT = Path(__file__).resolve().parents[1]


class ModernSpecTests(unittest.TestCase):
    def test_all_templates_render_complete_tikz(self):
        for source in (ROOT / "templates").glob("*.toml"):
            diagram = load_spec(source)
            tex = render_tex(diagram)
            self.assertIn(r"\begin{tikzpicture}", tex)
            self.assertIn(r"\end{document}", tex)
            for node in diagram.nodes:
                self.assertIn(f"({node.id})", tex)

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
