# Explore Colab

从本地用 **Google Colab** 的云端算力做探索，目前方向是视频生成。日常由 AI 通过 `colab` 命令行操作，手动操作走 `mise`。

## 目录结构

```text
.
├── AGENTS.md          # Agent 规则
├── mise.toml          # 手动操作入口：mise run whoami / credits / sessions
├── docs/              # 文档
├── experiments/       # 一个实验一个目录（脚本）
│   ├── paper-boat/        # 折纸船视频：check_deps / render / preview
│   ├── interactive-demo/  # colab exec / colab run 演示脚本
│   └── minimax-h3/        # MiniMax H3 批处理 runner（job.json -> Colab headless ComfyUI）
├── notebooks/         # 只放 .ipynb（演示 notebook、执行记录）
├── outputs/           # 下载回来的产物，如 mp4（不进 git）
└── scripts/           # 工具脚本，如 whoami.py（供 mise 调用）
```

## 文档

- [overview.md](docs/overview.md)：两条路径怎么选，以及后续探索
- [minimax-h3-roadmap.md](docs/minimax-h3-roadmap.md)：MiniMax H3 Demo 实测总结与下一步探索计划
- [colab-cli.md](docs/colab-cli.md)：Colab CLI 安装、鉴权、常用命令
- [github-roundtrip.md](docs/github-roundtrip.md)：GitHub 双向联动（手动路径）
- [api-and-mcp.md](docs/api-and-mcp.md)：REST API 与 MCP
