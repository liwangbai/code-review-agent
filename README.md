# 🤖 Code Review Agent

一个 AI 驱动的代码审查 Agent，集成 GitHub，自动分析 Pull Request 的 diff，给出优化建议、潜在 bug 告警与自动重构代码。

## ✨ 核心特性

- **多 Agent 并行审查** —— 5 个专业 Skill（安全 / 性能 / 风格 / Bug / 重构）通过 LangGraph `Send` API 并行分发，各司其职、结果自动合并。
- **RAG 语义检索** —— 代码库向量化 + 混合检索（向量 MMR + BM25 融合），为 LLM 补全改动周边的代码上下文。
- **Function Calling 工具调用** —— LLM 自主调用 linter、读取文件、检索知识库获取证据，而非凭空猜测。
- **双入口架构** —— MCP Server（可被 Claude Code 等 AI 宿主调用）+ REST API（SSE 流式输出进度）。
- **Human-in-the-loop** —— 提交前人工确认，AI 不会擅自把结论贴到别人的 PR 上。
- **断点恢复** —— LangGraph Checkpointer 状态持久化，审查中途崩溃可从断点继续。
- **可观测性** —— LangFuse 全链路追踪 LLM 调用。

## 🏗️ 架构

```
MCP Server (stdio) ─┐
                    ├── LangGraph StateGraph ──┬── 5 个 Skill（并行子代理）
FastAPI (HTTP)    ──┘                          ├── RAG Engine（ChromaDB + 混合检索）
                                               ├── LLM（Deepseek）
                                               └── Git Integration（PyGithub）
```

核心是一份 LangGraph 工作流，MCP 与 REST 只是两个薄适配入口。

## 🔄 工作流程

审查一个 PR 会经过 7 个阶段（由 LangGraph StateGraph 编排）：

```
fetch_diff → parse_diff → index_code → retrieve_context → run_skills → aggregate → output
  拉取diff     解析diff     索引代码库      检索上下文         并行审查      汇总报告    提交PR
```

其中 `run_skills` 通过 `Send` API 把「每个 diff chunk × 每个 skill」的组合并行分发，各 Skill 产出 `ReviewFinding` 后由 reducer（`operator.add`）自动汇回。

## 🛠️ 技术栈

| 层 | 技术 |
|----|------|
| LLM | Deepseek（LangChain ChatOpenAI） |
| Agent 框架 | LangChain + LangGraph（StateGraph + Send API） |
| Function Calling | LangChain `@tool` + `bind_tools()` |
| RAG | ChromaDB + sentence-transformers + 混合检索（MMR + BM25） |
| MCP | `mcp` 2.0 |
| Git | PyGithub + gitpython |
| Web API | FastAPI + uvicorn（SSE 流式） |
| 可观测性 | LangFuse |
| 配置 / 日志 | pydantic-settings + structlog |

## 🚀 快速开始

### 1. 安装

```bash
uv sync
```

### 2. 配置

```bash
cp .env.example .env
# 编辑 .env，填入：
#   DEEPSEEK_API_KEY   必填
#   GITHUB_TOKEN       做真实 PR 审查时必填
```

### 3. 运行

```bash
# REST API 模式（SSE 流式）
uv run code-review-agent --mode api

# MCP 模式（被 Claude Code 等 AI 宿主调用）
uv run code-review-agent --mode mcp
```

### 4. 调用

```bash
# 健康检查
curl http://localhost:8000/api/v1/health

# 列出可用 Skill
curl http://localhost:8000/api/v1/skills

# SSE 流式审查一个 PR
curl -N -X POST http://localhost:8000/api/v1/reviews \
  -H "Content-Type: application/json" \
  -d '{"repo_full_name":"owner/repo","pr_number":1}'
```

MCP 模式注册到 Claude Code：

```bash
claude mcp add code-review-agent -- code-review-agent --mode mcp
```

## 📁 项目结构

```
src/code_review_agent/
├── core/          # 领域模型 + LangGraph State 定义
├── git/           # GitHub 客户端 + diff 解析 + 审查提交
├── rag/           # 向量化、代码索引、混合检索、知识库
├── llm/           # Deepseek 客户端、工具集、agent 循环
├── skills/        # 可插拔 Skill 框架 + 5 个内置 Skill
├── graph/         # LangGraph 工作流（7 节点 + Send 并行分发）
├── mcp/           # MCP Server
└── api/           # FastAPI REST + SSE 流式
knowledge/         # 最佳实践知识库（Markdown）
scripts/           # 演示脚本
```

## 🧪 开发

```bash
make test        # 运行测试
make lint        # Lint 检查
make format      # 代码格式化
make typecheck   # 类型检查
```

## 📄 更多文档

- [PLAN.md](PLAN.md) —— 8 阶段实现计划
- [RAG_ARCHITECTURE_QA.md](RAG_ARCHITECTURE_QA.md) —— RAG 架构设计问答
