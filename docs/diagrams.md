# 工作流、图层与 TeX 图册

## 从模板出图

| 模板名 | 可以在图中修改的内容 |
| --- | --- |
| `flow-matching` | 端点分布、插值路径、速度回归目标、ODE 采样 |
| `diffusion-ddpm` | 离散加噪日程、噪声预测器、反向转移 |
| `schrodinger-bridge` | 参考扩散、端点边缘、交替投影与漂移采样 |
| `pinn-forward` | 配点、神经场、方程残差与目标函数 |
| `pinn-navier-stokes` | 稀疏速度观测、流函数与压力、自动微分、动量残差和物理系数 |

```sh
pnn init pinn-forward my_pde.toml
pnn render my_pde.toml -o output/my_pde -f tex
pnn render my_pde.toml -o output/my_pde -f pdf -f png --dpi 300
```

`-o` 给出不带扩展名的输出前缀。省略时，文件生成在 TOML 旁边。渲染总会写出可编辑的 TeX；省略 `-f` 时还会生成 PDF、SVG、PNG。PDF 需要 latexmk、pdfLaTeX、TikZ 和 Source Sans Pro 等宏包；SVG 和 PNG 还分别需要 Poppler 的 `pdftocairo` 和 `pdftoppm`。Windows 用户可用仓库根目录的 [render.ps1](../render.ps1)，Linux/macOS 用户可用 [render.sh](../render.sh)。

## 编辑一张工作流图

以下文件可以直接保存为 `example.toml`，用 `pnn render example.toml -f tex` 验证。

```toml
[diagram]
title = "Velocity predictor"
theme = "ocean"

[[nodes]]
id = "state"
kind = "samples"
title = "State and time"
symbol = 'x_t, t'

[[nodes]]
id = "velocity"
kind = "network"
title = "Velocity field"
symbol = 'v_\theta(x_t,t)'
column = 1

[[edges]]
from = "state"
to = "velocity"
style = "data"
```

- `column` 从左到右、`row` 从上到下排列。用 `column_gap`、`row_gap` 调整全图间距，`width` 和 `height` 控制单个框的最小尺寸。
- `symbol` 使用 LaTeX 数学语法，省略两侧的美元符号。TOML 单引号字符串可原样保留反斜杠。
- `[[edges]]` 用节点 ID 标明端点。`route` 可取 `straight`、`bend-left`、`bend-right` 或 `orthogonal`。有反馈环的训练流程可以直接连回已有节点。
- `[[groups]]` 用 `title` 和 `nodes = ["state", "velocity"]` 给一组节点加框。主题支持 `ocean`、`sunset` 和 `mono`。完整字段和枚举见 [规格定义](../plotneuralnet/spec.py)。

## 编译和扩展图册

从完整仓库的根目录执行 `latexmk -xelatex main.tex`，输出 `main.pdf`。图册使用 CTeX、Fandol、TikZ 和仓库中的示例插图。工作流模板单图的编译命令与中文图册的 XeLaTeX 命令分别对应不同入口。

1. 手工绘制的模型可参考 [Transformer 分节](../showcase/transformer.tex)。新增文件只需包含正文和 TikZ 图，节点与连线样式见 [style.tex](../showcase/style.tex)。
2. 由 Python 维护的模型可用 `pnn architecture … --fragment` 生成片段。编码块的完整重生成命令见 [根 README](../README.md)，对应的成品在 [showcase/generated/encoder.tex](../showcase/generated/encoder.tex)。
3. 在分节中用 `\input{showcase/generated/encoder}` 引图，在 [main.tex](../main.tex) 中用另一条 `\input` 决定分节顺序。工作流预览图和经典模型 PDF 则可用 `\includegraphics` 插入。
4. 编译后检查路径大小写、长公式换行、残差线与分支箭头。源文件与 PDF 可放在同一次提交中，发行工作流会从源码重新编译图册。

传统的三维 CNN 图可以从 [VGG16 的 TeX](../examples/VGG16/vgg16.tex) 开始，或在 `pyexamples/` 目录运行 `python test_simple.py` 和 `pdflatex test_simple.tex`。前者直接复用 `layers/` 图层，后者通过 `pycore/` 生成 TeX。
