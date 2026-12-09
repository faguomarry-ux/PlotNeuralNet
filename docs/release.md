# 构建与发行

[Build and release 工作流](../.github/workflows/release.yml) 将测试过的 Python 安装包和从当前提交编译的图册作为同一次构建的产物。运行记录及下载入口在 [GitHub Actions](https://github.com/faguomarry-ux/PlotNeuralNet/actions/workflows/release.yml)。

| 触发方式 | 构建、测试和保存附件 | 创建 GitHub Release |
| --- | --- | --- |
| 推送到 `master`、向 `master` 提交 PR | 是 | 否 |
| Actions 页面选择 **Run workflow** | 是，适合发行前演练 | 否 |
| 推送匹配包版本的 `v*` 标签 | 是，另核对标签版本 | 构建成功后发布 |

## 构建检查

1. 在 Ubuntu 上使用 Python 3.11，安装 CPU 版 PyTorch 和 ONNX，运行 `python -m unittest discover -v`，覆盖可选模型导入路径。
2. `python -m build` 先构建源码包，再从源码包构建 wheel。根目录 `templates/*.toml` 是模板的维护位置；setuptools 将这些文件装入 wheel 的 `plotneuralnet/templates/`。
3. 在单独虚拟环境安装 wheel，切换到仓库外，比较 `pnn list-templates` 与源码目录。逐个运行 `pnn init`，核对复制文件的内容，再用 `-f tex` 渲染。
4. 安装 XeLaTeX、中文字体及宏包，从 `main.tex` 编译 PDF。Actions 的 `release-assets` 附件包含 `.whl`、`.tar.gz` 和 `main.pdf`。

## 发布一个版本

准备版本时同步更新 [pyproject.toml](../pyproject.toml) 的 `project.version` 和 [包入口](../plotneuralnet/__init__.py) 的 `__version__`。CLI 从包入口读取版本。构建会核对已安装 wheel 的元数据和 `pnn --version`。

在目标提交的分支构建成功后，维护者可以推送版本标签。例如包版本确为 `2.0.0` 且该提交应正式发行时，执行：

```sh
git tag -a v2.0.0 -m "PlotNeuralNet Modern 2.0.0"
git push origin v2.0.0
```

标签运行会核对 `v` 后的版本号。发布作业只在标签推送且构建成功后取得仓库内容写权限，随后创建草稿、附上经过验证的三个文件并公开 Release。它使用 GitHub 提供的 `GITHUB_TOKEN`；发行目标是 [本仓库的 Releases](https://github.com/faguomarry-ux/PlotNeuralNet/releases)。

## 下载与复现

- 想阅读图册，下载 Release 的 `main.pdf`。想编辑整本图册，下载 GitHub 自动生成的仓库源码归档，或检出相应标签。
- 想使用命令行，下载 wheel 并执行 `python -m pip install 下载的文件.whl`，再运行 `pnn list-templates`。发行附件中的 `.tar.gz` 是供 Python 打包工具使用的源代码分发包。
- 本地复现打包时，在源码根目录运行 `python -m pip install build` 和 `python -m build`。将 `dist/` 下的 wheel 安装到新环境，在仓库外尝试 `pnn init flow-matching flow.toml` 与 `pnn render flow.toml -f tex`。
- 发布步骤中断后可重跑同一次运行。已有草稿会补传附件；同名版本已经公开时，重跑会保留已发布的附件。标签与包版本不匹配时，在构建日志的 wheel 验证步骤检查版本号。
