# MiniMax H3 探索总结与下一步计划

> 状态：**Demo 已跑通（2026-12-18）** — 已在 Google Colab L4 上走通「本地 `job.json` → `colab` CLI → 远程无头 ComfyUI → 逐镜拉回有声 MP4 → 自动 `colab stop`」完整闭环。

---

## 1. 当前已跑通的成果

### 代码与契约

位于 `experiments/minimax-h3/`，采用最小 Job 契约（可作为未来「画板 + 多适配器」的第一个 Colab 适配器）：

- `experiments/minimax-h3/run_job.py`：本机编排器（记前后 `colab usage`、申请/复用 GPU、上传 `job.json` 和参考图、分阶段执行、每镜跑完立刻 `colab download`、`finally` 强制 `colab stop`）。
- `experiments/minimax-h3/remote_worker.py`：远程执行脚本（拦 T4、装 ComfyUI、按 CUDA 版本自动下 `Comfy-Org/MiniMax-H3` 官方量化权重、启 `127.0.0.1:8188 --lowvram` 无头服务、提交 T2V/I2V workflow）。
- `experiments/minimax-h3/job.json`：默认测试清单（1 条纯文生视频 + 1 条首帧图生视频）。

### 首轮 L4 实测数据（2026-12-18）

实测环境：`NVIDIA L4 (22.03 GiB, CC 8.9, CUDA 13.0)`，自动选用 `int8_convrot` 权重；输出规格 `960×544`、`124` 帧（`24fps` = `5.17s`）、`8` 步 Turbo LoRA + 原生 `32kHz` 立体声。

| 阶段 / 产物      | 耗时     | 说明                                              |
| ---------------- | -------- | ------------------------------------------------- |
| 安装 ComfyUI     | `34.2s`  | `git clone --depth 1` + `pip install`             |
| 下载 5 个权重    | `125.2s` | 共 ~39.14 GiB 直下 `/content/ComfyUI/models`      |
| 启动 ComfyUI     | `26.0s`  | `127.0.0.1:8188 --lowvram`（不出公网）            |
| `shot01_t2v.mp4` | `240.2s` | T2V（含首次模型加载），`2.26 MB`                  |
| `shot02_i2v.mp4` | `177.1s` | I2V（权重已热），`1.40 MB`                        |
| **总计**         | `664.7s` | 余额 `397.71 → 397.25 CU`（**净耗 `0.46 CU`**，活跃会话 `0`） |

### 已沉淀的关键决策与避坑

| 主题             | 结论 / 做法                                                                          |
| ---------------- | ------------------------------------------------------------------------------------ |
| 权重存储位置     | **不存 Google Drive**，直下 `/content` 临时盘（2 分钟 / ~0.07 CU），靠同会话多镜批处理摊薄冷启动 |
| CLI 执行超时     | `colab exec` 默认 `--timeout` 仅 `30s`，必须显式传 `--timeout 1800` 且拆成 `setup` + 逐镜 `render` |
| 产物防丢失       | 每渲染完一镜立刻 `colab download`，不攒到整批结束                                    |
| 高峰期 L4 无卡   | 下午/晚间高峰 L4 容易 `503 Service Unavailable`，早上实测顺畅；后续可加 `L4 → A100 → G4` 回退 |

---

## 2. 下一步探索计划（供新会话直接接力）

### 阶段 A：分镜脚本管理 + 提示词语言对比

1. **建立脚本存放区**：在 `experiments/minimax-h3/` 下规划专门的脚本/分镜目录（例如 `jobs/` 或 `prompts/`），把测试案例、角色设定和参数沉淀成可复用的文件，而不是每次手改同一个 `job.json`。
2. **提示词语言实验（待确定）**：同一场景、同一 `seed` 下，对比三种写法在 MiniMax H3（Qwen3-VL 32B 文本编码器）上的画面遵循度与原生音效/人声质量：
   - 纯英文提示词；
   - 纯中文提示词；
   - 中英文双写（例如视觉/镜头用英文 + 中文对白/语境，或双语对照）。
   - 目标：确定后续写分镜提示词的默认规范。

### 阶段 B：真实参考物与多模态能力测试

1. **高质量首帧 I2V 实测**：替换当前的极简色块测试图 `refs/sample_ref.png`，换成真实的商品图、场景图或角色图，评估首帧锁定效果、运动自然度与音画同步。
2. **多参考图 / 角色一致性（Ref2VA）**：在 `remote_worker.py` 中扩展 `mode: "ref2va"`，接入官方 `minimax_h3_ref2va_pruned_*` 主干与 `ref2v_turbo_4step` LoRA，测试给多张参考物（`<Picture 1>`、`<Picture 2>` 等角色/道具/场景参考图）时的主体一致性。
3. **首尾帧转场（FLF2V）与多镜串联（可选）**：基于已有 `fl2va` 权重测试 `first_frame + last_frame` 转场，验证连续分镜拼接效果。

### 阶段 C：判断是否演进为「画板 + 多适配器」工具

- 先完成阶段 A 和阶段 B，拿到真实创作素材下的出片质量与批量耗时数据。
- 如果确实进入高频「角色库 + 多分镜 + 多算力池（Colab CU / Google Flow / 本地）」工作流，再在现有 `job.json` 契约之上套一层极薄的本地画板 UI，同时给 Colab 适配器补上 `L4 → A100 → G4` 自动回退。
