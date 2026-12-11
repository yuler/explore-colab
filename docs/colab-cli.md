# 方式二：Google Colab CLI

`google-colab-cli` 的命令是 `colab`。装好之后可以不打开浏览器，在终端里申请一台云端机器并执行代码。

## 1. 安装与鉴权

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

## 2. 常用命令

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

colab exec -s my-gpu -f experiments/interactive-demo/colab_interactive_demo.py
```

只跑一次、跑完就释放机器：

```bash
colab run --gpu T4 experiments/interactive-demo/colab_interactive_demo.py
```

脚本第一行可以写成 `#!/usr/bin/env -S colab run --gpu T4`。`chmod +x` 之后直接 `./script.py`，会自己去申请 GPU、执行，然后释放。

传文件、看记录、关掉会话：

```bash
# 上传到远程 /content
colab upload -s my-gpu ./data.csv /content/data.csv

# 把远程文件拉回本地
colab download -s my-gpu /content/model.pt ./models/model.pt

# 把这次会话导出成 Notebook
colab log -s my-gpu --output notebooks/run_session.ipynb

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
