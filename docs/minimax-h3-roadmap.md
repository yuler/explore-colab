# MiniMax H3 探索总结与下一步计划

> 状态：**Demo 已跑通（2026-12-18）** — 已在 Google Colab L4 上走通「本地 `job.json` → `colab` CLI → 远程无头 ComfyUI → 逐镜拉回有声 MP4 → 自动 `colab stop`」完整闭环。

按镜选型（t2v / i2v / ref2va 混用、烧字幕坑）：见 [`minimax-h3-mode-mixing.md`](./minimax-h3-mode-mixing.md)。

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

| 主题             | 结论 / 做法                                                                                                                |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 权重存储位置     | **不存 Google Drive**，直下 `/content` 临时盘（2 分钟 / ~0.07 CU），靠同会话多镜批处理摊薄冷启动                           |
| CLI 执行超时     | `colab exec` 默认 `--timeout` 仅 `30s`，拆成 `setup` + 逐镜 `render`                                                       |
| 代理闪断长连接   | `colab exec` 长 WebSocket 遇到本机代理/VPN 闪断会报 `Connection was lost` / `SSLEOFError` 且可能漏停机；`run_job.py` 已改为云端 `Popen(start_new_session=True)` 后台运行 + 本机 15s 短连接轮询 + 指数退避重试（含 `colab stop` 重试） |
| 产物防丢失       | 每渲染完一镜立刻 `colab download`，不攒到整批结束                                                                          |
| 禁止单镜生成 BGM | **01 复盘**：每 5 秒独立生成的钢琴/BGM 硬切会导致全片听感极度割裂；从 `02` 起全片提词显式加「无背景音乐」，只生成人声/旁白/环境音与漫画音效，后期统一铺一条连贯 BGM 并做人声闪避（ducking） |
| 镜头转场生硬     | **01 复盘**：纯 `ffmpeg concat` 硬切导致每 5.17s 音画同时生硬跳变；`stitch.py` 已升级支持 `xfade` 柔和转场、`acrossfade` 音频交叉淡化、单镜 `trim_start/trim_end` 裁切以及 `--bgm` 自动闪避混音 |
| 批渲染进度播报   | `run_job.py` 实时写入 `outputs/minimax-h3/<run_id>/progress.json`；Agent 启动批任务时挂定时唤醒（≤10 镜每 **5 分钟**、>10 镜长片每 **10 分钟**），在对话内发 2–3 行极简进度，任务完成后自动取消定时器 |
| 高峰期 L4 无卡   | 下午/晚间高峰 L4 容易 `503 Service Unavailable`，早上实测顺畅；后续可加 `L4 → A100 → G4` 回退                              |

---

## 2. 下一步探索计划（供新会话直接接力）

### 阶段 A：分镜脚本管理 + 提示词语言对比（已完成首轮闭环）

1. **建立项目制脚本存放区（已完成）**：在 `experiments/minimax-h3/projects/<序号>-<slug>/` 下按短片项目组织分镜（`storyboard.md`）、Gemini 网页端生图提示词（`gemini-prompts.md`）、首帧参考图（`refs/`）与批处理清单（`job.json`），并配套本地 `ffmpeg` 精剪拼接脚本 `experiments/minimax-h3/stitch.py`。
   - `01-rainy-night-warmth`（《雨夜暖灯》，已完成 5 镜 I2V 渲染与拼接，人物与光影一致性优秀，复盘沉淀了「去单镜 BGM + 音画转场」规范）。
   - `02-koufuju-niulanshan`（《口福居传说》，24 镜 Q 版搞笑动画 + 6 镜试水 `job.pilot.json`，已全量套用「无背景音乐」提词规范，待参考图就位后试水）。
2. **提示词语言实验（已验证中英双写，待 02 验证纯中文）**：`01` 验证了「英文画面/运镜 + 中文轻声台词」的画面遵循度与中文原生人声效果；`02` 将直接验证纯中文提词在 2D 国漫 Q 版与搞笑旁白/音效上的表现。

### 阶段 B：真实参考物与多模态能力测试

1. **高质量首帧 I2V 实测**：替换当前的极简色块测试图 `refs/sample_ref.png`，换成真实的商品图、场景图或角色图，评估首帧锁定效果、运动自然度与音画同步。
2. **多参考图 / 角色一致性（Ref2VA）**：在 `remote_worker.py` 中扩展 `mode: "ref2va"`，接入官方 `minimax_h3_ref2va_pruned_*` 主干与 `ref2v_turbo_4step` LoRA，测试给多张参考物（`<Picture 1>`、`<Picture 2>` 等角色/道具/场景参考图）时的主体一致性。
3. **首尾帧转场（FLF2V）与多镜串联（可选）**：基于已有 `fl2va` 权重测试 `first_frame + last_frame` 转场，验证连续分镜拼接效果。选型原则见 [`minimax-h3-mode-mixing.md`](./minimax-h3-mode-mixing.md)。

### 阶段 C：判断是否演进为「画板 + 多适配器」工具

- 先完成阶段 A 和阶段 B，拿到真实创作素材下的出片质量与批量耗时数据。
- 如果确实进入高频「角色库 + 多分镜 + 多算力池（Colab CU / Google Flow / 本地）」工作流，再在现有 `job.json` 契约之上套一层极薄的本地画板 UI，同时给 Colab 适配器补上 `L4 → A100 → G4` 自动回退。
