# Code Review Agent — Phased Implementation Plan

> 8 个阶段的详细实施计划，每个阶段有明确的 checklist 和验证标准。

## 进度总览

| Phase | 内容 | 状态 | 完成率 |
|-------|------|------|--------|
| 1 | 项目骨架 + Git 集成 | ✅ 完成 | 100% (17/17) |
| 2 | RAG 引擎 | ✅ 完成 | 100% (11/11) |
| 3 | LLM + Function Calling | ✅ 完成 | 100% (10/10) |
| 4 | LangGraph 工作流 | ✅ 完成 | 100% (11/11) |
| 5 | Skill 系统 | ✅ 完成 | 100% (10/10) |
| 6 | MCP Server | ✅ 完成 | 100% (3/3) |
| 7 | Web API | ✅ 完成 | 100% (9/9) |
| 8 | 可观测性 + 打磨 | ✅ 完成 | 100% (8/8) |

---

## Phase 1: 项目骨架 + 配置 + Git 集成 ✅ 已完成

**目标**: 可运行的项目骨架，能连接 GitHub 获取 PR diff。

### Checklist

- [x] `pyproject.toml` — 项目元数据 + 全部依赖声明
- [x] `.env.example` — 环境变量模板 (DEEPSEEK_API_KEY, GITHUB_TOKEN, etc.)
- [x] `.gitignore` — Python 项目标准忽略规则
- [x] `CLAUDE.md` — 项目上下文、技术栈、LLM 配置
- [x] `README.md` — 快速开始 + 架构说明
- [x] `Makefile` — install, test, lint, format, run-api, run-mcp
- [x] `src/code_review_agent/config.py` — pydantic-settings 配置类
- [x] `src/code_review_agent/core/models.py` — DiffChunk, ReviewFinding, ReviewReport, PullRequestInfo
- [x] `src/code_review_agent/core/state.py` — LangGraph ReviewState 定义
- [x] `src/code_review_agent/main.py` — CLI 入口骨架 (`--mode api|mcp`)
- [x] `src/code_review_agent/git/client.py` — GitHubClient (get_pr, get_diff, get_file_content, post_review)
- [x] `src/code_review_agent/git/diff_parser.py` — DiffParser.parse() 状态机（多文件 + hunk 合并 + 语言检测）
- [x] `src/code_review_agent/git/commenter.py` — ReviewReport → Markdown 格式化
- [x] `src/code_review_agent/utils/logging.py` — structlog JSON/Console 双模式
- [x] `src/code_review_agent/utils/async_utils.py` — gather_limit + retry
- [x] `src/code_review_agent/utils/cache.py` — TTL 内存缓存
- [x] `tests/unit/test_diff_parser.py` — 11 tests passed ✅

### 验证结果

```
uv run pytest -v
# 11 passed in 0.03s ✅
```

---

## Phase 2: RAG 引擎

**目标**: 索引代码仓库到 ChromaDB，语义搜索可用。

### Checklist

- [x] `src/code_review_agent/rag/embedder.py` — SentenceTransformer 封装
- [x] `src/code_review_agent/rag/chunker.py` — LangChain TextSplitter + AST 感知代码分块（`from_language`，未引入 tree-sitter）
- [x] `src/code_review_agent/rag/vector_store.py` — langchain-chroma Chroma 封装（cosine 距离 + delete_where）
- [x] `src/code_review_agent/rag/indexer.py` — CodebaseIndexer (全量索引 + hash 缓存增量)
- [x] `src/code_review_agent/rag/retriever.py` — 混合检索 (MMR + BM25 融合，RRF 融合 + 代码友好分词)
- [x] `src/code_review_agent/rag/knowledge_base.py` — 知识库索引 + 查询
- [x] `knowledge/best_practices/python_style.md`
- [x] `knowledge/best_practices/security_owasp.md`
- [x] `knowledge/best_practices/performance_patterns.md`
- [x] `knowledge/best_practices/common_bugs.md`
- [x] `tests/integration/test_rag_pipeline.py`

### 验证标准

索引一个小型仓库，查询 "handle null values" 返回相关代码片段。

### 验证结果

```
uv run pytest -v
# 13 passed in 3.68s ✅
```

---

## Phase 3: LLM 层 + Function Calling

**目标**: LLM 能通过工具与代码交互，自主调用 linter 和搜索。

### Checklist

- [x] `src/code_review_agent/llm/deepseek_client.py` — ChatDeepSeek (ChatOpenAI + deepseek base_url)
- [x] `src/code_review_agent/llm/tool_registry.py` — 工具收集 + bind_tools + 执行器
- [x] `src/code_review_agent/llm/tools/git_tools.py` — get_file_content（get_blame 后置：PyGithub 无 blame API）
- [x] `src/code_review_agent/llm/tools/lint_tools.py` — run_ruff, run_mypy（对代码片段跑，优雅降级）
- [x] `src/code_review_agent/llm/tools/rag_tools.py` — search_codebase, get_best_practices
- [x] `src/code_review_agent/llm/prompts.py` — SYSTEM_PROMPT + human 模板
- [x] `src/code_review_agent/llm/output_parser.py` — 结构化工具输出（submit_findings → ReviewFinding）
- [x] `src/code_review_agent/llm/agent.py` — 极简 agent 循环（Phase 4/5 由 LangGraph 取代）
- [x] `tests/unit/test_tool_registry.py`
- [x] `tests/integration/test_llm_tool_loop.py` (mock LLM)

### 验证标准

给 LLM 一个 diff chunk，LLM 自主调用 `run_linter`、`get_file_content`，最终返回结构化 ReviewFinding。

### 验证结果

```
uv run pytest -v
# 19 passed ✅
```

注：输出解析采用「结构化工具输出」（submit_findings 工具）而非 PydanticOutputParser 的 JSON 解析，可靠性更高；`agent.py` 为验证脚手架，Phase 5 会被 LangGraph agent 取代。

---

## Phase 4: LangGraph 工作流

**目标**: 完整的审查 StateGraph 端到端可运行。

### Checklist

- [x] `src/code_review_agent/core/state.py` — 占位 dict → 真 TypedDict（findings/errors 用 operator.add reducer）
- [x] `src/code_review_agent/graph/review_graph.py` — build_review_graph()（依赖注入）
- [x] `src/code_review_agent/graph/nodes/fetch_diff.py`
- [x] `src/code_review_agent/graph/nodes/parse_diff.py`
- [x] `src/code_review_agent/graph/nodes/index_code.py` — 浅克隆 base 分支 + 索引
- [x] `src/code_review_agent/graph/nodes/retrieve_context.py`
- [x] `src/code_review_agent/graph/nodes/run_skills.py` — 单 agent 串行（Send API 并行留到 Phase 5）
- [x] `src/code_review_agent/graph/nodes/aggregate.py`
- [x] `src/code_review_agent/graph/nodes/output.py`
- [x] `src/code_review_agent/graph/edges/routing.py` — 空 diff 短路
- [x] `src/code_review_agent/git/commenter.py` — 补 submit_review 提交逻辑
- [x] `tests/integration/test_review_graph.py`

### 验证标准

运行完整 Graph，对真实 PR 得到 ReviewReport。

### 验证结果

```
uv run pytest -q
# 21 passed ✅
```

注：`run_skills` 在 Phase 4 是单 agent 串行占位（复用 Phase 3 的 review_chunk），Phase 5 换成 Send API 并行分发到各 Skill 子图；`index_code` 按 base 分支名浅克隆（精确到 base.sha 的生产级方案后置）。

---

## Phase 5: Skill 系统

**目标**: 可插拔 Skill 框架 + 5 个内置 Skill Agent。

### Checklist

- [x] `src/code_review_agent/skills/base.py` — ReviewSkill ABC + AgentReviewSkill + @skill 装饰器 + build_skill_prompt
- [x] `src/code_review_agent/skills/registry.py` — SkillRegistry + load_builtin_skills + discover_skills（自动发现）
- [x] `src/code_review_agent/skills/context.py` — SkillReviewContext
- [x] `src/code_review_agent/skills/builtin/security_review.py`
- [x] `src/code_review_agent/skills/builtin/performance_review.py`
- [x] `src/code_review_agent/skills/builtin/style_review.py`
- [x] `src/code_review_agent/skills/builtin/bug_detection.py`
- [x] `src/code_review_agent/skills/builtin/refactor_suggest.py`
- [x] `skills/example_custom_skill.py`
- [x] `tests/unit/test_skill_registry.py`

### 验证标准

`categories=["security"]` 只运行安全审查 Skill，返回结构化 ReviewFinding[]。

### 验证结果

```
uv run pytest -q
# 28 passed ✅
```

注：`run_skills` 已从 Phase 4 的单 agent 串行升级为 Send API 并行分发——每个 (chunk, skill) 组合调度一个 `run_skill` worker，findings 用 `operator.add` reducer 汇回。Phase 3 的 `run_agent_loop` 仍作为每个 skill 内部的 agent 循环引擎（未被 LangGraph 取代，两层循环各司其职）。

---

## Phase 6: MCP Server

**目标**: Agent 作为 MCP Server 被 Claude Code 调用。

### Checklist

- [x] `src/code_review_agent/mcp/server.py` — MCP stdio server（mcp 2.0 `MCPServer` + `@tool` 装饰器）
- [x] `src/code_review_agent/mcp/tool_definitions.py` — review_pr, review_diff, list_skills, search_codebase
- [x] `tests/integration/test_mcp_server.py` — MCP server 工具注册 + 调用测试
- [x] `src/code_review_agent/main.py` — `--mode mcp` 接入真实启动

### 验证结果

```
uv run pytest -q
# 31 passed ✅
```

注：mcp 库为 2.0.0（重写版），用 `MCPServer` + `@mcp.tool()`（非老版 FastMCP）；`review_diff` 复用完整 graph 但把 GitHub/RAG 换成桩（无仓库可索引）；`search_codebase` 需显式传 `collection_name`。

### 验证标准

```bash
claude mcp add code-review-agent -- code-review-agent --mode mcp
# 在 Claude Code 中: 调用 review_pr(owner/repo, pr_number)
```

---

## Phase 7: Web API + 流式输出

**目标**: REST API + SSE streaming 实时审查进度。

### Checklist

- [x] `src/code_review_agent/api/app.py` — create_app() 工厂
- [x] `src/code_review_agent/api/deps.py` — 依赖注入框架
- [x] `src/code_review_agent/api/schemas.py` — 请求/响应 Pydantic 模型
- [x] `src/code_review_agent/api/routes/health.py` — GET /health
- [x] `src/code_review_agent/api/routes/review.py` — POST /reviews（SSE 流式）+ POST /reviews/diff（同步）
- [x] `src/code_review_agent/api/routes/skills.py` — GET /skills（接 SkillRegistry）
- [x] `src/code_review_agent/api/middleware.py` — Request ID + 计时
- [x] SSE streaming 流式输出（LangGraph `astream` 集成）
- [x] `tests/integration/test_api_endpoints.py`

### 验证标准

```bash
curl -X POST localhost:8000/api/v1/reviews \
  -H "Content-Type: application/json" \
  -d '{"repo_full_name":"owner/repo","pr_number":1}'
# SSE 流式返回审查进度
```

### 验证结果

```
uv run pytest -q
# 35 passed ✅
```

注：`POST /reviews` 用 `graph.astream(stream_mode="updates")` 逐节点产出 SSE 进度事件，`aggregate` 节点产出 `report` 事件；`review_diff` 复用完整 graph 但把 GitHub/RAG 换成桩。`get_review_graph` 作为 FastAPI 依赖，测试时通过 `dependency_overrides` 注入假 graph。

---

## Phase 8: 可观测性 + 打磨

**目标**: 生产级打磨与可观测性。

### Checklist

- [x] LangFuse 集成 — LLM 调用全链路追踪（`langfuse.langchain.CallbackHandler`，读 `LANGFUSE_*` 环境变量）
- [x] LangGraph Checkpointer (SqliteSaver) — 状态持久化 + 断点恢复（`langgraph-checkpoint-sqlite`）
- [x] Human-in-the-loop — `interrupt_before=["output"]` 提交前确认
- [x] 错误处理 — GitHub API 限流重试（`Retry`）、LLM 超时（`request_timeout`）+ 重试（`max_retries`）
- [x] `Dockerfile`
- [x] `README.md` — 快速开始、架构说明
- [x] `Makefile` — install, test, lint, format, run-api, run-mcp
- [x] `scripts/demo.sh` — 演示脚本

### 验证标准

完整 Demo 流程走通：MCP mode 被 Claude Code 调用 → API mode curl 调用 → 流式进度 → 断点恢复。

### 验证结果

```
uv run pytest -q
# 37 passed ✅
```

注：`build_review_graph` 新增 `checkpointer` / `interrupt_before` 可选参数（测试用 `InMemorySaver`，生产用 `create_sqlite_checkpointer()`）。LangFuse 集成需真实 `LANGFUSE_*` 环境变量 + 账号才能验证，代码为 best-effort（未配置时自动跳过）。

---

## 后续扩展方向

按推荐优先级：

1. **LangGraph Checkpointer + 断点恢复** (0.5天)
2. **Human-in-the-loop** (0.5天)
3. **Streaming 流式输出** (0.5天)
4. **LangFuse 可观测性** (0.5天)
5. **Multi-Agent 协作** (1天)
6. **MCP Client 消费外部工具** (1天)
7. **Web UI (Streamlit)** (1天)
8. **GitHub Actions CI/CD 集成** (0.5天)
