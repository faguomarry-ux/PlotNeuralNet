# 从模型定义导出网络结构

`pnn architecture` 的输入可以是可导入的 Python 工厂、模型类或 ONNX 文件。它把节点与依赖交给同一个布局器。对于 PyTorch，模型可以使用随机初始化参数，导出过程无需训练数据。下面所有仓库相对路径均从根目录运行。

## PyTorch 项目

```sh
python -m pip install -e ".[torch]"
pnn architecture encoder:EncoderBlock --project-root examples/architecture --view graph --depth 1 -o output/encoder.tex
latexmk -xelatex -outdir=output output/encoder.tex
```

第一部分 `encoder` 是模块名，第二部分 `EncoderBlock` 是其中可调用的类或工厂。`--project-root` 指定包含该模块或 Python 包的目录。导出会执行模块导入和构造函数，因此应传入项目中实际负责构建模型的入口。工厂可自行调用 `eval()` 来选择推理模式，追踪沿用实例当前的模式。[可运行的编码块](../examples/architecture/encoder.py)

| 选项 | 适用场景 |
| --- | --- |
| `--kwargs '{"width":128,"heads":8}'` | 用 JSON 对象给工厂传入关键字参数。此示例适用于上述编码块 |
| `--depth 1` | 将直接子模块作为叶节点。省略时 FX 可继续展开自定义模块，标准库叶模块仍显示为单次调用 |
| `--submodule layer1.0` | 单独查看 ResNet 一类模型的某个子模块，名字按模型自己的模块路径填写 |
| `--view graph` | 要求前向依赖图。FX 遇到数据值控制的 Python 分支等情况时，命令报告错误 |
| `--view modules` | 绘制已注册模块的包含关系，虚线表示父子关系 |
| `--view auto` | 默认先尝试前向依赖图，失败时在终端报告原因，并在图中标明模块层级 |
| `--fragment` | 输出可用 `\input` 引入的 TikZ 片段；默认输出完整的独立文档 |

前向图的每一个节点对应一次调用，同一层被调用两次会出现两个节点。残差连接来自前向函数的操作数。相同来源在图中合并为一条依赖边，TeX 节点注释保留调用参数。导出器不需要示例张量，未知的中间张量形状不会由名称推算。[PyTorch FX](https://docs.pytorch.org/docs/stable/fx.html)

## ONNX 文件

```sh
python -m pip install -e ".[onnx]"
pnn architecture model.onnx -o output/model.tex
```

把 `model.onnx` 换成实际路径。导入器按 ONNX 图中的命名张量连接顶层算子，从模型中读取已有的输入输出形状。权重通常写入算子说明；直接作为模型输出的初始化器单独显示。多输出算子的端口名保存在 TeX 注释里。`If` 和 `Loop` 等带子图的算子作为一个节点展示，来自外层作用域的依赖也会连入该节点。

## 手写结构

把下面内容保存为 `my_model.py`。每个 `Layer` 有唯一的 ID 和显示名称，`inputs` 填前驱 ID。角色可选 `input`、`op`、`parameter`、`output`。允许先引用后声明的节点；未知 ID、重复 ID 和有向环会在生成时报告。

```python
from plotneuralnet import Architecture, Layer

def build():
    return Architecture("Residual block", (
        Layer("x", "Input", role="input"),
        Layer("h", "Linear", ("x",), detail="64 -> 64"),
        Layer("y", "Add", ("x", "h"), role="output"),
    ))
```

```sh
pnn architecture my_model:build --fragment -o output/residual.tex
```

已有 Python 对象也可直接传给 `from_torch(model)`、`from_onnx(path)` 或 `render_architecture(build(), fragment=True)`。前两者返回 `Architecture`，后者返回 TeX 字符串。为新框架编写适配器时，先将调用和输入关系转换成这两个数据类，就能复用现有布局与输出逻辑。[接口定义](../plotneuralnet/architecture.py) · [现有适配器](../plotneuralnet/model_import.py)
