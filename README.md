# PlotNeuralNet Modern

## 项目来源与维护声明

本仓库基于 HarisIqbal88 的 PlotNeuralNet，由 faguomarry-ux 独立维护。原项目提供用于绘制神经网络结构的 LaTeX/TikZ 图层、Python 接口和示例。本维护版增加了 TOML 渲染器和命令行工具，可绘制生成模型的训练与采样过程，也可绘制 PINN、PDE 和计算流体力学工作流。[原项目](https://github.com/HarisIqbal88/PlotNeuralNet) · [当前维护仓库](https://github.com/faguomarry-ux/PlotNeuralNet)

原项目采用 MIT 许可证，版权署名为 `Copyright (c) 2018 HarisIqbal88`。引用原始绘图库时可使用上游发布的 DOI。[许可证](LICENSE) · [原项目 DOI](https://doi.org/10.5281/zenodo.2526396)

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


