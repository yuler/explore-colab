# 🚀 Explore Colab

本项目记录从**本地开发环境**使用 **Google Colab 云端算力**（免费/付费 GPU/TPU）的做法。

现在有两条已经走通的路径：

1. **GitHub 双向联动（免克隆直达 + 反向提交）**：适合可视化交互、教学演示与团队共享；
2. **Google Colab CLI（终端直连）**：适合脚本、批处理，以及把代码直接发到远程运行时执行。

文末有一条还没做的扩展：本地写完常用代码后，把需要 GPU 的部分发到远程 Colab 上跑，并弄清模型权重该放在 Drive、Colab 磁盘还是本机。

---

## 📂 仓库里有什么

```text
.
├── README.md                               # 本项目说明指南
├── requirements.txt                        # 本地/云端依赖清单
├── notebooks/                              # 交互式 Notebook（方式一）
│   ├── 01_colab_quickstart_benchmark.ipynb # 硬件检测、PyTorch CUDA 基准测试、Drive 挂载
│   └── 02_interactive_eda_and_plot.ipynb   # 交互式控件 (ipywidgets)、Colab 数据表、动态绘图
└── scripts/                                # 独立脚本（方式二）
    └── colab_interactive_demo.py           # 既可在编辑器里交互运行，也可 colab exec / colab run
```

1. **[01_colab_quickstart_benchmark.ipynb](notebooks/01_colab_quickstart_benchmark.ipynb)**  
   [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yuler/explore-colab/blob/main/notebooks/01_colab_quickstart_benchmark.ipynb)  
   *CPU / 显存检测、CUDA 大矩阵乘法（对比 CPU 与 GPU 耗时）、Google Drive 挂载并写入文件。*

2. **[02_interactive_eda_and_plot.ipynb](notebooks/02_interactive_eda_and_plot.ipynb)**  
   [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yuler/explore-colab/blob/main/notebooks/02_interactive_eda_and_plot.ipynb)  
   *Colab 数据表、滑动条与下拉框筛选后重绘、特征相关性热力图。*

---

## 📊 两条路径怎么选

| 维度 | 方式一：GitHub 双向联动 | 方式二：Google Colab CLI |
| :--- | :--- | :--- |
| **核心机制** | 用固定 URL 打开 GitHub 上的 Notebook；在 Colab 里改完再提交回去 | 官方 CLI（包名 `google-colab-cli`，命令 `colab`）在本地终端申请运行时并执行代码 |
| **交互界面** | 浏览器里的 Jupyter（图表、Widget、富文本） | 本地终端、REPL，或把脚本发到远程执行 |
| **硬件加速** | 右上角 Connect 下拉菜单 → Change runtime type，切换 GPU/TPU (T4, L4, A100, TPU) | 创建时指定，例如 `colab new --gpu T4` |
| **适用场景** | 数据可视化、交互调试、Notebook 评审与展示 | 自动化、长时间训练、把本地脚本丢到云端 GPU 上跑 |
| **环境依赖** | Git 与浏览器 | Python / `uv`，安装 `google-colab-cli` 并完成 Google 账号鉴权 |

---

## 📌 方式一：GitHub 双向联动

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

---

## 💻 方式二：Google Colab CLI

`google-colab-cli` 的命令是 `colab`。装好之后可以不打开浏览器，在终端里申请一台云端机器并执行代码。

### 1. 安装与鉴权

```bash
# 使用 uv 安装 (推荐)
uv tool install google-colab-cli

# 或使用 pip
pip install google-colab-cli
```

**鉴权：**

- **OAuth 浏览器登录**：首次执行 `colab repl` 或 `colab new` 会打开浏览器授权（凭证在 `~/.config/colab-cli/`）。
- **ADC**（适合 Agent / 无头机器）：

  ```bash
  gcloud auth application-default login \
    --scopes=openid,\
  https://www.googleapis.com/auth/cloud-platform,\
  https://www.googleapis.com/auth/userinfo.email,\
  https://www.googleapis.com/auth/colaboratory
  ```

- 查看当前会话：`colab sessions`

### 2. 常用命令

申请运行时：

```bash
# CPU
colab new -s my-cpu

# GPU（支持 T4, L4, A100, H100 等，是否分得到取决于账号额度）
colab new -s my-gpu --gpu T4

# TPU（支持 v5e1, v6e1）
colab new -s my-tpu --tpu v5e1
```

在已有会话里执行代码。单行代码从标准输入送入，不能写成位置参数；本地文件用 `-f`。同一会话里内核状态会保留。

```bash
echo "import torch; print('CUDA 可用:', torch.cuda.is_available())" | colab exec -s my-gpu

colab exec -s my-gpu -f scripts/colab_interactive_demo.py
```

只跑一次、跑完就释放机器：

```bash
colab run --gpu T4 scripts/colab_interactive_demo.py
```

脚本第一行可以写成 `#!/usr/bin/env -S colab run --gpu T4`。`chmod +x` 之后直接 `./script.py`，会自己去申请 GPU、执行，然后释放。

传文件、看记录、关掉会话：

```bash
# 上传到远程 /content
colab upload -s my-gpu ./data.csv /content/data.csv

# 把远程文件拉回本地
colab download -s my-gpu /content/model.pt ./models/model.pt

# 把这次会话导出成 Notebook
colab log -s my-gpu --output run_session.ipynb

# 释放一个有名字的会话，避免空转计费
colab stop -s my-gpu
```

`colab` 没有 `stop --all`。不加 `-s` 时，只有本地恰好记录了一个会话才会停掉它。有名字的会话用 shell 逐个停：

```bash
colab sessions | sed -n 's/^\[\([^?][^]]*\)\].*/\1/p' | xargs -r -n1 colab stop -s
```

`colab sessions` 里名字是 `[?]` 的，是服务器上还在、本地没有记录的分配。`colab stop -s` 按本地名字查找，shell 停不掉它们。这种才需要调用 CLI 内部的释放接口：

```bash
"$(dirname "$(readlink -f "$(command -v colab)")")/python" - <<'PY'
from colab_cli.common import state

_, assignments = state.sync_sessions()
for assignment in assignments:
    print(f"[colab] Unassign {assignment.endpoint}")
    state.client.unassign(assignment.endpoint)
PY
```

---

## 🔌 进阶：REST API 与 MCP

这两条是 CLI 下面的编程接口，用来把 Colab 嵌进自己的工具或 Agent。日常手跑笔记本或脚本不必先看这里。

### REST API

[Google Colab REST API](https://developers.google.com/colab/api/reference/rest) 用 HTTP 管理运行时的创建、查询、执行和停止。

### MCP（Model Context Protocol）

[Google Colab MCP](https://developers.google.com/colab/api/reference/mcp) 是官方 MCP Server。编码智能体（如 Claude、Cursor Agent）可以自己申请 GPU/TPU、在对话里执行代码并取回结果。

---

## 后续探索

本地把常用代码写完，再把需要 GPU 的那一段发到远程 Colab 上跑。运行环境是 Colab 虚拟机，不是本机。这条还没做，先记在这里。

- [ ] 模型权重放哪：下到 Google Drive（关掉会话还在）、下到 Colab 磁盘 `/content`（快，会话结束就没了），还是先下到本机再用 `colab upload` 传上去
- [ ] 本地保留编写和 CPU 逻辑；推理或训练里吃 GPU 的部分用 `colab exec -f` 或 `colab run --gpu` 发到云上
- [ ] 跑完用 `colab download` 把结果拉回本地，并确认 Drive 里的权重下次会话还能直接挂上用

`colab exec` 和 `colab run` 已经能把脚本送上云。还没验证的是权重落点、会话复用，以及「本地写、云上跑 GPU」这一整段怎么接起来。
