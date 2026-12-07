"""Read model definitions into the same architecture representation as manual graphs."""

from __future__ import annotations

from pathlib import Path

from .architecture import Architecture, Layer


def from_torch(model, *, view: str = "auto", depth: int | None = None) -> Architecture:
    """Trace the model in its current mode, without example tensors or training."""
    try:
        import torch
        from torch import fx, nn
    except ImportError as exc:
        raise ValueError("PyTorch import requires torch in the project environment") from exc
    if not isinstance(model, nn.Module):
        raise ValueError("Expected a torch.nn.Module instance")
    if view not in {"auto", "graph", "modules"} or (depth is not None and depth < 1):
        raise ValueError("Use view auto/graph/modules and a positive module depth")

    title = type(model).__name__
    diagnostic = ""
    if view != "modules":
        class Tracer(fx.Tracer):
            def is_leaf_module(self, module, qualname):
                at_limit = depth is not None and len(qualname.split(".")) >= depth
                return at_limit or super().is_leaf_module(module, qualname)

        try:
            with torch.no_grad():
                graph = Tracer().trace(model)
        except Exception as exc:
            diagnostic = f"FX could not trace {title}: {type(exc).__name__}: {exc}"
            if view == "graph":
                raise ValueError(diagnostic) from exc
        else:
            layers = []
            for node in graph.nodes:
                detail = ""
                if node.op == "call_module":
                    module = model.get_submodule(str(node.target))
                    label = type(module).__name__
                    config = module.extra_repr()
                    if isinstance(module, nn.MultiheadAttention):
                        config = f"d={module.embed_dim}, heads={module.num_heads}"
                    elif isinstance(module, nn.Sequential):
                        config = f"{len(module)} modules"
                    detail = f"{node.target}: {config}".rstrip(": ")
                elif node.op == "call_function":
                    label = getattr(node.target, "__name__", str(node.target))
                    detail = str(node.args)
                else:
                    label = str(node.target)
                    if node.op == "call_method":
                        detail = str(node.args)
                if node.kwargs:
                    detail = " ".join(filter(None, (detail, str(dict(node.kwargs)))))
                role = {"placeholder": "input", "get_attr": "parameter", "output": "output"}.get(node.op, "op")
                parents = tuple(parent.name for parent in node.all_input_nodes)
                signature = f"args={node.args}, kwargs={dict(node.kwargs)}"
                layers.append(Layer(node.name, label, parents, detail, role, signature))
            return Architecture(title, tuple(layers))

    # A registered child is a containment relationship, not a forward edge.
    layers = [Layer("root", title)]
    def visit(module, parent, level, ancestors):
        if depth is not None and level >= depth:
            return
        for name, child in module.named_children():
            key = f"{parent}.{name}"
            layers.append(Layer(key, type(child).__name__, (parent,), key.removeprefix("root.")))
            if id(child) not in ancestors:
                visit(child, key, level + 1, ancestors | {id(child)})
    visit(model, "root", 0, {id(model)})
    return Architecture(title, tuple(layers), "hierarchy", diagnostic)


def from_onnx(path: str | Path) -> Architecture:
    """Read graph-level operators and tensor dependencies, without external weights."""
    try:
        import onnx
    except ImportError as exc:
        raise ValueError("ONNX import requires the optional 'onnx' package") from exc
    graph = onnx.load(str(path), load_external_data=False).graph
    params = {item.name for item in graph.initializer}
    params.update(item.values.name for item in graph.sparse_initializer)
    sources = {}
    layers = []

    def shape(value):
        tensor = value.type.tensor_type
        if not tensor.HasField("shape"):
            return ""
        return "[" + ", ".join(
            str(dim.dim_value) if dim.HasField("dim_value") else dim.dim_param or "?"
            for dim in tensor.shape.dim
        ) + "]"

    for i, value in enumerate(graph.input):
        if value.name not in params:
            key = f"in{i}"
            sources[value.name] = key
            layers.append(Layer(key, value.name, detail=shape(value), role="input"))
    # Weight tensors are implicit operator parameters, except when returned directly.
    for i, value in enumerate(graph.output):
        if value.name in params:
            key = f"weight{i}"
            sources[value.name] = key
            layers.append(Layer(key, value.name, role="parameter"))
    def captures(op):
        # ONNX subgraphs (notably If/Loop) can refer to tensors in the outer scope.
        for attr in op.attribute:
            nested = [attr.g] if attr.type == onnx.AttributeProto.GRAPH else attr.graphs
            for body in nested:
                local = {value.name for value in (*body.input, *body.initializer)}
                local.update(item.values.name for item in body.sparse_initializer)
                local.update(name for child in body.node for name in child.output)
                used = [value.name for value in body.output]
                for child in body.node:
                    used.extend(child.input)
                    used.extend(captures(child))
                yield from (name for name in used if name and name not in local)

    for i, op in enumerate(graph.node):
        key = f"op{i}"
        operands = [*op.input, *dict.fromkeys(captures(op))]
        missing = [name for name in operands if name and name not in sources and name not in params]
        if missing:
            raise ValueError(f"Unresolved ONNX input to {op.op_type}: {missing}")
        inputs = tuple(sources[name] for name in operands if name in sources)
        weights = [name for name in operands if name in params]
        attrs = [f"{a.name}={onnx.helper.get_attribute_value(a)}" for a in op.attribute
                 if a.type in {onnx.AttributeProto.INT, onnx.AttributeProto.FLOAT, onnx.AttributeProto.INTS}]
        detail = " / ".join(filter(None, [op.name, ", ".join(attrs), ", ".join(weights)]))
        label = f"{op.domain}::{op.op_type}" if op.domain else op.op_type
        signature = f"operands={list(op.input)!r}, results={list(op.output)!r}"
        layers.append(Layer(key, label, inputs, detail, signature=signature))
        sources.update({name: key for name in op.output if name})
    for i, value in enumerate(graph.output):
        if value.name not in sources:
            raise ValueError(f"Unresolved ONNX output: {value.name}")
        layers.append(Layer(f"out{i}", value.name, (sources[value.name],), shape(value), "output"))
    return Architecture(graph.name or Path(path).stem, tuple(layers))
