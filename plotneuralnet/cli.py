"""Command line interface: one command from TOML to publication assets."""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from . import __version__
from .spec import load_spec
from .architecture import Architecture, render_architecture
from .model_import import from_onnx, from_torch
from .tikz import render_tex


PACKAGE = Path(__file__).resolve().parent
# Wheels install the TOML files under the package; checkouts keep their public paths.
TEMPLATES = PACKAGE / "templates"
if not TEMPLATES.is_dir():
    TEMPLATES = PACKAGE.parent / "templates"
FORMATS = ("tex", "pdf", "svg", "png")


def _run(command: list[str], cwd: Path) -> None:
    try:
        subprocess.run(command, cwd=cwd, check=True, text=True, capture_output=True)
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required tool '{command[0]}' was not found on PATH") from exc
    except subprocess.CalledProcessError as exc:
        details = (exc.stdout or "") + (exc.stderr or "")
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{details[-4000:]}") from exc


def compile_assets(tex_path: Path, formats: set[str], dpi: int = 220) -> list[Path]:
    produced = [tex_path]
    if formats == {"tex"}:
        return produced

    _run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", tex_path.name], tex_path.parent)
    pdf_path = tex_path.with_suffix(".pdf")
    produced.append(pdf_path)

    if "svg" in formats:
        svg_path = tex_path.with_suffix(".svg")
        # Poppler handles current Ghostscript releases more reliably than
        # dvisvgm's optional PDF backend on Windows.
        _run(["pdftocairo", "-svg", pdf_path.name, svg_path.name], tex_path.parent)
        produced.append(svg_path)

    if "png" in formats:
        prefix = tex_path.with_suffix("")
        _run(["pdftoppm", "-singlefile", "-png", "-r", str(dpi), pdf_path.name, prefix.name], tex_path.parent)
        produced.append(tex_path.with_suffix(".png"))

    for suffix in (".aux", ".fdb_latexmk", ".fls", ".log", ".out"):
        temporary = tex_path.with_suffix(suffix)
        if temporary.exists():
            temporary.unlink()

    if "pdf" not in formats:
        produced = [path for path in produced if path.suffix != ".pdf"]
    return produced


def command_render(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).resolve()
    diagram = load_spec(spec_path)
    output = Path(args.output).resolve() if args.output else spec_path.with_suffix("")
    output.parent.mkdir(parents=True, exist_ok=True)
    tex_path = output.with_suffix(".tex")
    tex_path.write_text(render_tex(diagram), encoding="utf-8")
    formats = set(args.format or FORMATS)
    formats.add("tex")
    assets = compile_assets(tex_path, formats, args.dpi)
    print("Generated:")
    for asset in assets:
        if asset.exists() and (asset.suffix.lstrip(".") in formats):
            print(f"  {asset}")
    return 0


def command_init(args: argparse.Namespace) -> int:
    source = TEMPLATES / f"{args.template}.toml"
    if not source.exists():
        choices = ", ".join(path.stem for path in sorted(TEMPLATES.glob("*.toml")))
        raise ValueError(f"Unknown template '{args.template}'. Available: {choices}")
    destination = Path(args.destination).resolve()
    if destination.exists() and not args.force:
        raise FileExistsError(f"'{destination}' already exists; pass --force to replace it")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    print(f"Created {destination}")
    print(f"Next: pnn render {destination}")
    return 0


def command_list(_: argparse.Namespace) -> int:
    for path in sorted(TEMPLATES.glob("*.toml")):
        spec = load_spec(path)
        try:
            print(f"{path.stem:22} {spec.title}")
        except UnicodeEncodeError:
            # A redirected Windows console may only support the active code page.
            print(path.stem)
    return 0


def command_architecture(args: argparse.Namespace) -> int:
    if args.source.lower().endswith(".onnx"):
        if args.depth is not None or args.view != "auto" or args.kwargs != "{}" or args.submodule:
            raise ValueError("ONNX takes a file path; Python model options do not apply")
        graph = from_onnx(args.source)
    else:
        module_name, sep, factory_name = args.source.partition(":")
        if not sep or not module_name or not factory_name:
            raise ValueError("Use a Python module:factory or the path to an ONNX model")
        kwargs = json.loads(args.kwargs)
        if not isinstance(kwargs, dict):
            raise ValueError("--kwargs must be a JSON object")
        sys.path.insert(0, str(Path(args.project_root).resolve()))
        try:
            factory = getattr(importlib.import_module(module_name), factory_name)
            model = factory(**kwargs)
            if isinstance(model, Architecture):
                if args.depth is not None or args.view != "auto" or args.submodule:
                    raise ValueError("Module view, depth and submodule apply only to PyTorch")
                graph = model
            else:
                if args.submodule:
                    model = model.get_submodule(args.submodule)
                graph = from_torch(model, view=args.view, depth=args.depth)
        except (ImportError, AttributeError, TypeError) as exc:
            raise ValueError(f"{args.source}: {exc}") from exc
        finally:
            sys.path.pop(0)
    if graph.diagnostic:
        print(f"{graph.diagnostic}\nExporting registered module hierarchy.", file=sys.stderr)
    source = render_architecture(graph, fragment=args.fragment)
    destination = Path(args.output)
    if destination.suffix.lower() != ".tex":
        raise ValueError("--output must name a .tex file")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source, encoding="utf-8")
    print(f"{graph.view}: {len(graph.layers)} nodes -> {destination}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pnn", description="Draw generative models, PINNs and scientific ML workflows")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    architecture = commands.add_parser("architecture", help="export a Python model or ONNX graph to editable TikZ")
    architecture.add_argument("source", help="importable module:factory, or path to an ONNX file")
    architecture.add_argument("-o", "--output", required=True, help="destination .tex file")
    architecture.add_argument("--fragment", action="store_true", help="emit a tikzpicture for LaTeX input")
    architecture.add_argument("--project-root", default=".", help="Python import root of the model project")
    architecture.add_argument("--kwargs", default="{}", help="model factory arguments as a JSON object")
    architecture.add_argument("--view", choices=("auto", "graph", "modules"), default="auto")
    architecture.add_argument("--depth", type=int, help="treat PyTorch modules at this depth as leaves")
    architecture.add_argument("--submodule", help="export a named PyTorch submodule in isolation")
    architecture.set_defaults(func=command_architecture)

    render = commands.add_parser("render", help="render TOML to TeX/PDF/SVG/PNG")
    render.add_argument("spec", help="input TOML specification")
    render.add_argument("-o", "--output", help="output path without extension")
    render.add_argument("-f", "--format", action="append", choices=FORMATS, help="format to emit; repeat as needed (default: all)")
    render.add_argument("--dpi", type=int, default=220, help="PNG resolution (default: 220)")
    render.set_defaults(func=command_render)

    init = commands.add_parser("init", help="copy a research-ready starter template")
    init.add_argument("template", help="template name")
    init.add_argument("destination", nargs="?", default="diagram.toml")
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=command_init)

    listing = commands.add_parser("list-templates", help="show included templates")
    listing.set_defaults(func=command_list)
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        return args.func(args)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
