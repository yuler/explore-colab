# 进阶：REST API 与 MCP

这两条是 CLI 下面的编程接口，用来把 Colab 嵌进自己的工具或 Agent。日常手跑笔记本或脚本不必先看这里。

## REST API

[Google Colab REST API](https://developers.google.com/colab/api/reference/rest) 用 HTTP 管理运行时的创建、查询、执行和停止。

## MCP（Model Context Protocol）

[Google Colab MCP](https://developers.google.com/colab/api/reference/mcp) 是官方 MCP Server。编码智能体（如 Claude、Cursor Agent）可以自己申请 GPU/TPU、在对话里执行代码并取回结果。
