# PlotNeuralNet Modern 项目手册

本项目将网络结构和科研工作流转换为可编辑的 LaTeX/TikZ 图。已有模型可以直接从 Python 或 ONNX 导入；论文中的抽象结构可以用 Python 描述；生成模型的训练与采样步骤则可以从 TOML 模板开始。阅读现成图册可直接打开 [main.pdf](../main.pdf)。

| 手头的材料 | 从哪里开始 | 得到什么 |
| --- | --- | --- |
| 一个能实例化的 PyTorch 模型，或一个 ONNX 文件 | [模型结构导出](architecture.md) | 调用依赖图、可独立编译的 TeX，或供图册引用的片段 |
| 只有论文中的层与连线 | [手写 Python 结构](architecture.md#手写结构) | 与模型导入共用布局的 TikZ 图 |
| 生成模型、PINN 的训练或采样步骤 | [TOML 工作流](diagrams.md#从模板出图) | 可修改的规格、TeX、PDF、SVG、PNG |
| CNN 的三维特征图或整本中文图册 | [传统图层与图册](diagrams.md#编译和扩展图册) | 单幅网络图或带书签的图册 |
| 需要向用户交付一个版本 | [构建与发行](release.md) | 经测试的 wheel、Python 源码包与图册 PDF |

## 安装并生成第一张图

在源码仓库的根目录，用 Python 3.11 或以上版本运行以下命令。可编辑安装后，修改本地 Python 文件即可再次出图。

```sh
python -m pip install -e .
pnn list-templates
pnn init flow-matching my_flow.toml
pnn render my_flow.toml -f tex -o output/my_flow
```

最后一个命令生成 `output/my_flow.tex`。仅生成 TeX 时，基础安装就够用。导入 PyTorch 模型可在已有 PyTorch 环境中安装本项目；导入 ONNX 可用 `python -m pip install -e ".[onnx]"`。安装 wheel 的用户同样可以通过 `pnn` 访问内置模板。项目仓库还包含整本图册的源码、素材和上游示例。

## 项目结构

| 目录或文件 | 维护内容 |
| --- | --- |
| [plotneuralnet/architecture.py](../plotneuralnet/architecture.py) | 网络节点、输入依赖、拓扑布局与 TikZ 输出 |
| [plotneuralnet/model_import.py](../plotneuralnet/model_import.py) | 将 PyTorch 和 ONNX 转成统一的网络结构 |
| [plotneuralnet/spec.py](../plotneuralnet/spec.py) 与 [tikz.py](../plotneuralnet/tikz.py) | 读取 TOML，检查节点、连线和分组，生成工作流图 |
| [plotneuralnet/cli.py](../plotneuralnet/cli.py) | `architecture`、`list-templates`、`init`、`render` 四个命令 |
| [templates/](../templates/) 与 [examples/](../examples/) | 五个内置工作流模板、网络定义、经典模型与预览图 |
| [layers/](../layers/)、[pycore/](../pycore/) 与 [pyexamples/](../pyexamples/) | 原项目的立体图层、Python 绘图接口与调用示例 |
| [main.tex](../main.tex) 与 [showcase/](../showcase/) | 图册入口、分节、共用样式与插入的模型图 |
| [tests/](../tests/) 与 [发行工作流](../.github/workflows/release.yml) | 模型导入、模板和命令行测试，以及安装包和图册的构建 |

本维护版由 faguomarry-ux 维护，原始图层和示例来自 HarisIqbal88 的 PlotNeuralNet。使用与引用信息见 [上游仓库](https://github.com/HarisIqbal88/PlotNeuralNet)、[原项目 DOI](https://doi.org/10.5281/zenodo.2526396) 和 [MIT 许可证](../LICENSE)。
