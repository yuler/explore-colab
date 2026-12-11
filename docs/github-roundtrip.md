# 方式一：GitHub 双向联动（手动路径）

Colab 可以用下面这种 URL 直接打开公开仓库里的 `.ipynb`（私有仓库第一次要授权 GitHub App）：

```text
https://colab.research.google.com/github/<用户名>/<仓库名>/blob/<分支名>/<Notebook路径>.ipynb
```

本仓库的例子：

```text
https://colab.research.google.com/github/yuler/explore-colab/blob/main/notebooks/01_colab_quickstart_benchmark.ipynb
```

```mermaid
flowchart LR
    A["本地代码编辑<br/>(VS Code / Cursor)"] -->|"git push"| B["GitHub 远程仓库<br/>(yuler/explore-colab)"]
    B -->|"浏览器直达 URL<br/>/ GitHub 徽章"| C["Google Colab<br/>(连接 GPU/TPU 运算)"]
    C -->|"文件 -> 在 GitHub 中保存副本"| B
    B -->|"git pull"| A
```

1. **本地编写并推送**：改好 Notebook 后 `git push origin main`。
2. **云端打开**：点上面的直达链接或徽章，在 Colab 里接上运行时再执行。
3. **云端提交回去**：菜单 **「文件」→「在 GitHub 中保存副本」**。仓库选 `yuler/explore-colab`，分支 `main`，文件路径保持原来的 `notebooks/...ipynb`，再写提交说明。
4. **拉回本地**：`git pull`。回来的是这份笔记本和单元格输出。虚拟机磁盘上另外新建的文件不会一起回来。

笔记本或 Markdown 里可以放一枚徽章，点下去就是同一条直达链接：

```markdown
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yuler/explore-colab/blob/main/notebooks/01_colab_quickstart_benchmark.ipynb)
```

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yuler/explore-colab/blob/main/notebooks/01_colab_quickstart_benchmark.ipynb)

## Colab 里需要装的包

演示 notebook 用到下面这些包（原 `requirements.txt`，不在本机安装）：

```text
# Core Data Science & Interactive Python
torch
numpy
pandas
matplotlib
psutil
ipywidgets
```
