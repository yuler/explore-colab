# 概览：两条路径怎么选

| 维度 | 方式一：GitHub 双向联动 | 方式二：Google Colab CLI |
| :--- | :--- | :--- |
| **核心机制** | 用固定 URL 打开 GitHub 上的 Notebook；在 Colab 里改完再提交回去 | 官方 CLI（包名 `google-colab-cli`，命令 `colab`）在本地终端申请运行时并执行代码 |
| **交互界面** | 浏览器里的 Jupyter（图表、Widget、富文本） | 本地终端、REPL，或把脚本发到远程执行 |
| **硬件加速** | 右上角 Connect 下拉菜单 → Change runtime type，切换 GPU/TPU (T4, L4, A100, TPU) | 创建时指定，例如 `colab new --gpu T4` |
| **适用场景** | 数据可视化、交互调试、Notebook 评审与展示 | 自动化、长时间训练、把本地脚本丢到云端 GPU 上跑 |
| **环境依赖** | Git 与浏览器 | Python / `uv`，安装 `google-colab-cli` 并完成 Google 账号鉴权 |

## 后续探索

本地把常用代码写完，再把需要 GPU 的那一段发到远程 Colab 上跑。运行环境是 Colab 虚拟机，不是本机。这条还没做，先记在这里。

- [ ] 模型权重放哪：下到 Google Drive（关掉会话还在）、下到 Colab 磁盘 `/content`（快，会话结束就没了），还是先下到本机再用 `colab upload` 传上去
- [ ] 本地保留编写和 CPU 逻辑；推理或训练里吃 GPU 的部分用 `colab exec -f` 或 `colab run --gpu` 发到云上
- [ ] 跑完用 `colab download` 把结果拉回本地，并确认 Drive 里的权重下次会话还能直接挂上用

`colab exec` 和 `colab run` 已经能把脚本送上云。还没验证的是权重落点、会话复用，以及「本地写、云上跑 GPU」这一整段怎么接起来。
