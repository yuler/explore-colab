# MiniMax H3 Batch Runner (Colab GPU + Headless ComfyUI)

用本机 `colab` CLI 驱动远程 Google Colab GPU 上的无头 ComfyUI（`127.0.0.1:8188`，不出公网），按统一 `job.json` 契约批量生成 MiniMax H3 有声视频（T2V / I2V），拉回 MP4 与耗点账单后自动 `colab stop`。

## 最小 Job 契约（也是未来画板适配器的雏形）

- **输入**：`job.json` + 可选本地参考图（`refs/`）
- **输出**：`outputs/minimax-h3/<timestamp>/`
  - `<shot_id>.mp4`（960×544，124 帧，24fps，带 32kHz 立体声）
  - `metrics.json`（含 `cu_before` / `cu_after` / `cu_used`、各阶段耗时、GPU 信息）

默认使用 `Comfy-Org/MiniMax-H3` 官方量化权重（按 Colab CUDA 版本自动匹配 `fp8_scaled` 或 `int8_convrot`），直下到远程 `/content/ComfyUI/models` 临时盘，跑完后 `finally` 强制 `colab stop`。

## 架构决策

### 权重不缓存到 Google Drive，保持 `/content` 即用即丢直下（2026-12-18）

- **决策**：不在 Google Drive 中持久缓存 ~39 GiB 模型权重；每次新会话直接从 HuggingFace 拉取到 Colab 本地 NVMe `/content/ComfyUI/models`，通过同会话 `job.json` 批量连跑多镜来摊薄冷启动。
- **依据（实测）**：
  1. Colab 机房直拉 5 个权重（~39.14 GiB）仅耗时 **125.2s**（约 2 分钟），折合 L4 算力仅约 **0.07 CU**（< $0.01）。
  2. 存 Google Drive 会长期占用 40 GB 网盘空间，且 `colab` CLI 无头模式下 `drive.mount()` 需人工交互授权，破坏全自动链路；从 Drive FUSE 拷回本地 NVMe 同样需要 1–2 分钟，几乎没有净收益。
  3. 同一 `job.json` 会话内所有镜头共享 `/content` 权重，攒批连跑即可将冷启动成本摊薄到几乎可忽略。

## 运行方式

先确认本机 `colab` CLI 已鉴权：

```bash
colab usage
colab sessions
```

启动批任务（默认 1 条 T2V + 1 条 I2V）：

```bash
python3 experiments/minimax-h3/run_job.py experiments/minimax-h3/job.json
```

如果替换自己的角色参考图，覆盖 `experiments/minimax-h3/refs/sample_ref.png` 或修改 `job.json` 中的 `ref_image` 即可。

## 进展记录

### 2026-12-17

- 已完成 `run_job.py`、`remote_worker.py`、`job.json` 和默认测试参考图 `refs/sample_ref.png`。
- 已完成 `colab usage` 重新鉴权，当前账号余额 **398.41 compute units**，活跃会话 0。
- 两次尝试申请 `L4` GPU（17:51、18:03）均在内部重试约 3 分钟后返回 `503 Service Unavailable`（当前时段 L4 资源池暂时无卡）；安全兜底正常，消耗 **0.0 CU**，无残留会话。
- **卡型与库存查看方式**：
  - 网页端：Colab 菜单 `Runtime → Change runtime type` 查看账号可选 GPU（`T4` / `L4` / `A100` / `G4` / `H100`），连上后点右上角资源条看实时 `units/hr`。
  - CLI：`colab new --gpu <卡名>` 无提前查库存接口，无卡报 `503`，无权限报 `400`；连上后用 `colab usage` 看实时速率。

### 2026-12-18（L4 全链路跑通）

- 修复两个关键边界：
  - `colab exec` 默认 `--timeout` 仅 `30s`，已显式改为 `--timeout 1800`，并将 `remote_worker.py` 拆为 `setup` + 逐镜 `render`（每完成一镜立刻 `colab download`）。
  - 给 `get_usage()` 加了 3 次重试兜底，并给 `run_job.py` 增加了 `--reuse-session`。
- **实测环境**：`NVIDIA L4 (22.03 GiB, CC 8.9, CUDA 13.0)`，自动命中 `int8_convrot` 官方量化权重。
- **实测账单**（输出目录 `outputs/minimax-h3/20261218-101117/`）：

| 阶段 / 产物      | 耗时     | 备注                                                |
| ---------------- | -------- | --------------------------------------------------- |
| 安装 ComfyUI     | `34.2s`  | `git clone --depth 1` + `pip install`               |
| 下载 5 个权重    | `125.2s` | 共 ~39.14 GiB 直下 `/content`，无需 Google Drive    |
| 启动 ComfyUI     | `26.0s`  | `127.0.0.1:8188 --lowvram`（不出公网）              |
| `shot01_t2v.mp4` | `240.2s` | T2V（含首次加载），`960×544` 24fps 5.17s + 32kHz 立体声 |
| `shot02_i2v.mp4` | `177.1s` | I2V（权重已热），`960×544` 24fps 5.17s + 32kHz 立体声  |
| **总计**         | `664.7s` | 余额 `397.71 → 397.25 CU`（**消耗 `0.46 CU`**，活跃会话 `0`） |

### 下一步

1. 看完两段实测成片效果后，用自己的角色参考图和分镜替换 `job.json` 做批量出片测试。
2. 根据实际使用频率，决定是否在这套 `job.json` 契约之上做本地「画板 + 多适配器」（以及给 Colab 适配器加上 `L4 → A100 → G4` 自动回退）。
