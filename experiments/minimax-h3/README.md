# MiniMax H3 Batch Runner (Colab GPU + Headless ComfyUI)

用本机 `colab` CLI 驱动远程 Google Colab GPU 上的无头 ComfyUI（`127.0.0.1:8188`，不出公网），按统一 `job.json` 契约批量生成 MiniMax H3 有声视频（T2V / I2V），拉回 MP4 与耗点账单后自动 `colab stop`。

## 最小 Job 契约（也是未来画板适配器的雏形）

- **输入**：`job.json` + 可选本地参考图（`refs/`）
- **输出**：`outputs/minimax-h3/<timestamp>/`
  - `<shot_id>.mp4`（960×544，124 帧，24fps，带 32kHz 立体声）
  - `metrics.json`（含 `cu_before` / `cu_after` / `cu_used`、各阶段耗时、GPU 信息）

默认使用 `Comfy-Org/MiniMax-H3` 官方量化权重（按 Colab CUDA 版本自动匹配 `fp8_scaled` 或 `int8_convrot`），直下到远程 `/content/ComfyUI/models` 临时盘，跑完后 `finally` 强制 `colab stop`。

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

### 下一步（明天继续）

1. 先在非高峰时段直接重试 L4：
   ```bash
   python3 experiments/minimax-h3/run_job.py experiments/minimax-h3/job.json
   ```
2. 若 L4 仍然持续 503，可把 `job.json` 里的 `"gpu": "L4"` 临时改为 `"A100"`（或 `"G4"`）先跑通整条链路并拿到实测耗时与 CU 账单。
3. 跑通后根据实测的冷启动时间、CU 消耗和成片质量，再决定是否在此 Job 契约之上套一层本地「画板 + 多适配器」工具（以及给 Colab 适配器加上 `L4 → A100 → G4` 自动回退）。
