# PlotNeuralNet Modern

[项目手册](docs/README.md) · [模型结构导出](docs/architecture.md) · [工作流与图册](docs/diagrams.md) · [构建与发行](docs/release.md)

## 项目来源与维护声明

本仓库基于 HarisIqbal88 的 PlotNeuralNet，由 faguomarry-ux 独立维护。原项目提供用于绘制神经网络结构的 LaTeX/TikZ 图层、Python 接口和示例。本维护版增加了 TOML 渲染器和命令行工具，可绘制生成模型的训练与采样过程，也可绘制 PINN、PDE 和计算流体力学工作流。[原项目](https://github.com/HarisIqbal88/PlotNeuralNet) · [当前维护仓库](https://github.com/faguomarry-ux/PlotNeuralNet)

原项目采用 MIT 许可证，版权署名为 `Copyright (c) 2018 HarisIqbal88`。引用原始绘图库时可使用上游发布的 DOI。[许可证](LICENSE) · [原项目 DOI](https://doi.org/10.5281/zenodo.2526396)

## 从 Python 项目生成网络结构 TeX

所有结构共用 `Architecture`（一张图）、`Layer`（一次调用或一个模块）和一个 TikZ 渲染器。卷积、残差、注意力、拼接及自定义算子都由节点及其输入依赖表达。模型名无需登记。安装到已有模型的 Python 环境时，在本仓库运行 `python -m pip install -e .`；导入 PyTorch 或 ONNX 需要相应的库，也可分别选择安装 `".[torch]"` 或 `".[onnx]"`。

| 输入 | 入口 | 图的含义 |
| --- | --- | --- |
| 项目中的 PyTorch 模型类或工厂 | `architecture 包.模块:工厂` 或 `from_torch(model)` | FX 记录前向调用的依赖，包括函数、方法、重复调用、分支和汇合 |
| ONNX 文件 | `architecture model.onnx` 或 `from_onnx(path)` | 读取顶层算子、命名张量和已有输入输出形状；权重并入算子说明，控制流子图保留为一个算子 |
| 其他框架或手工抽象 | Python 工厂返回 `Architecture` | 通过 `Layer.inputs` 明确指定依赖，可省略框架安装 |

**直接使用现有项目。** 下例用仓库内的未训练编码块演示。对自己的项目，把 `--project-root` 换成 Python 的导入根目录，把 `encoder:EncoderBlock` 换成模型构造函数。构造器需要参数时用 `--kwargs` 传入 JSON 对象。导入会执行项目的模块代码和构造函数，应选用只构建模型的入口。

```sh
python -m plotneuralnet architecture encoder:EncoderBlock --project-root examples/architecture --view graph --depth 1 --fragment -o showcase/generated/encoder.tex
python -m plotneuralnet architecture torchvision.models:resnet18 --depth 1 -o output/resnet.tex
python -m plotneuralnet architecture model.onnx -o output/model.tex
```

默认生成可用 XeLaTeX 独立编译的文档。`--fragment` 只输出 `tikzpicture`，可在加载 TikZ 的主文件中直接 `\input`。示例的可编辑源码与实际生成结果：[编码块定义](examples/architecture/encoder.py) · [生成的 TeX](showcase/generated/encoder.tex) · [图册插入位置](showcase/from-python.tex)。

**控制粒度和追踪行为。** `--depth 1` 将直接子模块折叠为单个调用节点。`--submodule layer1.0` 可单独展开指定模块。`--view graph` 要求成功追踪；`--view auto` 在追踪失败时报告原因并返回模块包含关系；`--view modules` 直接绘制包含关系。FX 使用模型当前模式，无需训练、检查点或样例张量。依赖数据值的控制流可能无法符号追踪。连接线合并相同来源的依赖，TeX 源码的节点注释保留调用参数或 ONNX 张量端口，未知的中间张量尺寸留空。[PyTorch FX 文档](https://docs.pytorch.org/docs/stable/fx.html)

**以相同方式描述自定义网络。** 下面的工厂仅使用本项目和 Python 标准库，输出的三个节点及跳连采取相同的布局规则。

```python
from plotneuralnet import Architecture, Layer

def build():
    return Architecture("Residual MLP", (
        Layer("x", "Input", role="input"),
        Layer("h", "MLP", ("x",), detail="64 -> 128 -> 64"),
        Layer("y", "Residual sum", ("x", "h"), role="output"),
    ))
```

将代码存为 `my_model.py` 后运行 `python -m plotneuralnet architecture my_model:build -o output/mlp.tex`。在 Python 中也可直接调用 `render_architecture(build(), fragment=True)` 获取字符串。

## TeX 网络结构图册

图册从 Transformer 的残差连接、交叉注意力和单头张量运算开始，随后展开 DiT、扩散 U-Net 与时间条件向量场，并收录经典 CNN、PINN 和生成模型工作流。[阅读 PDF](main.pdf) · [主文件](main.tex) · [分节源码](showcase/)

在仓库根目录运行 `latexmk -xelatex main.tex` 即可编译。使用带有 CTeX、Fandol 字体、TikZ 和 latexmk 的 TeX Live 环境即可。展示所需的示例插图已随仓库提供。

主文件通过 `\input{showcase/transformer}` 等语句指定各节顺序。要添加模型，在 `showcase/` 新建一个只含正文和 TikZ 图的 `.tex` 文件，再在 `main.tex` 的相应位置加入一行 `\input`。共用的节点与连线样式位于 [style.tex](showcase/style.tex)。

## 生成模型图集

| 模型与模板 | 图中展示的过程 | 方法来源 |
| --- | --- | --- |
| [Flow Matching](templates/flow-matching.toml) | 独立配对噪声与数据，在线性插值路径上回归速度，再从新噪声出发积分 ODE | [Lipman 等，ICLR 2023](https://arxiv.org/abs/2210.02747) |
| [去噪扩散概率模型（DDPM）](templates/diffusion-ddpm.toml) | 在随机时间步加噪并训练噪声预测器，采样时从高斯先验开始逐步反向去噪 | [Ho 等，NeurIPS 2020](https://arxiv.org/abs/2006.11239) |
| [薛定谔桥](templates/schrodinger-bridge.toml) | 给定参考扩散与两个端点分布，用迭代比例拟合（IPF）交替施加边缘约束，再沿拟合的正向 SDE 采样 | [De Bortoli 等，NeurIPS 2021](https://arxiv.org/abs/2106.01357) |

![Flow Matching 的速度回归与 ODE 采样](examples/generative/flow-matching.png)

<details>
<summary>查看 DDPM 与薛定谔桥的流程图</summary>

![DDPM 的噪声预测与反向采样](examples/generative/diffusion-ddpm.png)

![薛定谔桥的端点投影与正向采样](examples/generative/schrodinger-bridge.png)

</details>

在仓库根目录运行以下命令即可复制模板并出图。将 `flow-matching` 换成 `diffusion-ddpm` 或 `schrodinger-bridge` 即可切换模型。

```sh
python -m plotneuralnet init flow-matching my_flow.toml
python -m plotneuralnet render my_flow.toml -o output/my_flow
```

修改 TOML 中节点的 `symbol` 可替换框内的主公式。该字段使用 LaTeX 数学语法，省略两侧的 `$`。节点的 `column`、`row` 控制位置，`edges` 定义连线。[维护待办](TODO.md)

## Quick start

From the repository root, use Python 3.11 or later to generate editable TikZ source:

```powershell
python -m plotneuralnet list-templates
python -m plotneuralnet init pinn-navier-stokes my_research.toml
python -m plotneuralnet render my_research.toml -o output/my_research -f tex
```

The result is `output/my_research.tex`. Omit `-f tex` to also produce PDF, SVG and
PNG once the compilation tools listed below are available on your PATH.
The PowerShell wrapper renders the included Navier–Stokes example in all four formats:

```powershell
.\render.ps1 examples\ModernPINN\navier_stokes.toml output\navier_stokes
```

### Why this fits PINN / CFD work

- Semantic components for domains, observations, collocation points, neural
  fields, automatic differentiation, PDE operators, objectives, solvers and
  inverse parameters.
- TOML specs use only Python 3.11's standard library; there is no YAML parser or
  plotting runtime to install.
- Three clean themes (`ocean`, `sunset`, `mono`) and vector-first output.
- Explicit edge semantics distinguish data flow, physics constraints,
  gradients and optimization feedback.
- The included Navier-Stokes example follows the continuous-time inverse-flow
  setup from Raissi et al. (2019): sparse velocity data, a stream-function and
  pressure network, automatic derivatives, momentum residuals and inferred
  physical parameters.

See [`templates/pinn-navier-stokes.toml`](templates/pinn-navier-stokes.toml) for
the full research workflow or [`templates/pinn-forward.toml`](templates/pinn-forward.toml)
for a compact forward-PDE template. Every title, formula, position and connection
can be edited in TOML without touching TikZ.

### CLI

```text
pnn list-templates
pnn init TEMPLATE [DESTINATION]
pnn render SPEC [-o OUTPUT] [-f tex|pdf|svg|png] [--dpi 220]
```

Install the `pnn` command in editable mode if desired:

```powershell
python -m pip install -e .
pnn render examples/ModernPINN/navier_stokes.toml
```

Requirements for compiled assets are `latexmk`, a LaTeX distribution with
TikZ, and Poppler (`pdftocairo`/`pdftoppm`). `-f tex` works without those tools.

## Original PlotNeuralNet examples and usage

The examples and Python API below come from the upstream project.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.2526396.svg)](https://doi.org/10.5281/zenodo.2526396)

### Examples

Following are some network representations:

<p align="center"><img  src="https://user-images.githubusercontent.com/17570785/50308846-c2231880-049c-11e9-8763-3daa1024de78.png" width="85%" height="85%"></p>
<h6 align="center">FCN-8 (<a href="https://www.overleaf.com/read/kkqntfxnvbsk">view on Overleaf</a>)</h6>


<p align="center"><img  src="https://user-images.githubusercontent.com/17570785/50308873-e2eb6e00-049c-11e9-9587-9da6bdec011b.png" width="85%" height="85%"></p>
<h6 align="center">FCN-32 (<a href="https://www.overleaf.com/read/wsxpmkqvjnbs">view on Overleaf</a>)</h6>


<p align="center"><img  src="https://user-images.githubusercontent.com/17570785/50308911-03b3c380-049d-11e9-92d9-ce15669017ad.png" width="85%" height="85%"></p>
<h6 align="center">Holistically-Nested Edge Detection (<a href="https://www.overleaf.com/read/jxhnkcnwhfxp">view on Overleaf</a>)</h6>

### Getting Started
1. Install the following packages on Ubuntu.
    * Ubuntu 16.04
        ```
        sudo apt-get install texlive-latex-extra
        ```

    * Ubuntu 18.04.2
Base on this [website](https://gist.github.com/rain1024/98dd5e2c6c8c28f9ea9d), please install the following packages.
        ```
        sudo apt-get install texlive-latex-base
        sudo apt-get install texlive-fonts-recommended
        sudo apt-get install texlive-fonts-extra
        sudo apt-get install texlive-latex-extra
        ```

    * Windows
    1. Download and install [MikTeX](https://miktex.org/download).

2. Execute the example as followed.
    ```
    cd pyexamples/
    python test_simple.py
    pdflatex test_simple.tex
    ```

### LaTeX usage

See [`examples`](examples) directory for usage.

### Python usage

First, create a new directory and a new Python file:

    $ mkdir my_project
    $ cd my_project
    vim my_arch.py

Add the following code to your new file:

```python
import sys
sys.path.append('../')
from pycore.tikzeng import *

# defined your arch
arch = [
    to_head( '..' ),
    to_cor(),
    to_begin(),
    to_Conv("conv1", 512, 64, offset="(0,0,0)", to="(0,0,0)", height=64, depth=64, width=2 ),
    to_Pool("pool1", offset="(0,0,0)", to="(conv1-east)"),
    to_Conv("conv2", 128, 64, offset="(1,0,0)", to="(pool1-east)", height=32, depth=32, width=2 ),
    to_connection( "pool1", "conv2"),
    to_Pool("pool2", offset="(0,0,0)", to="(conv2-east)", height=28, depth=28, width=1),
    to_SoftMax("soft1", 10 ,"(3,0,0)", "(pool1-east)", caption="SOFT"  ),
    to_connection("pool2", "soft1"),
    to_end()
    ]

def main():
    namefile = str(sys.argv[0]).split('.')[0]
    to_generate(arch, namefile + '.tex' )

if __name__ == '__main__':
    main()
```

Now, run the program as follows:

    python my_arch.py
    pdflatex my_arch.tex


