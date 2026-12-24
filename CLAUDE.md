# CLAUDE.md — Code Review Agent

## Project Overview

AI-powered code review agent that integrates with GitHub repositories. Automatically analyzes pull request diffs during Code Review, providing optimization suggestions, potential bug warnings, and auto-generated refactored code.

## Tech Stack

| Layer | Library |
|-------|---------|
| Language | Python 3.12+ |
| LLM | Deepseek-v4 (via `langchain-openai` ChatOpenAI + custom `base_url`) |
| Agent Framework | LangChain + LangGraph |
| Function Calling | LangChain `@tool` decorator + `bind_tools()` |
| MCP | `mcp` >= 1.5.0 |
| RAG | ChromaDB + sentence-transformers + LangChain retrievers |
| Git | PyGithub + gitpython |
| Web API | FastAPI + uvicorn |
| Config | pydantic-settings |
| Logging | structlog |
| Observability | LangFuse |
| Package Manager | uv |

## LLM Configuration

Deepseek-v4 uses an OpenAI-compatible API:
- **Base URL**: `https://api.deepseek.com/v1` (env: `DEEPSEEK_BASE_URL`)
- **Model**: `deepseek-chat` (env: `DEEPSEEK_MODEL`)
- **Auth**: `DEEPSEEK_API_KEY` environment variable

Use `langchain-openai.ChatOpenAI` with `base_url` pointing to Deepseek.

## Architecture

```
MCP Server (stdio) ─┐
                    ├── LangGraph StateGraph (review_graph.py) ──┬── Skills (Agent subgraphs)
FastAPI (HTTP)    ──┘                                           ├── RAG Engine
                                                                ├── LLM (Deepseek-v4)
                                                                └── Git Integration
```

The core is a **LangGraph StateGraph** that orchestrates:
1. `fetch_diff` → 2. `parse_diff` → 3. `index_code` → 4. `retrieve_context` → 5. `run_skills` → 6. `aggregate` → 7. `output`

Each Skill is a LangGraph agent subgraph with its own tool-calling loop.

## Key Design Decisions

- **LangGraph over hand-written orchestration**: StateGraph provides checkpointer, streaming, interrupt/resume for free
- **LangChain over raw SDK**: Unified interface for tools, prompts, retrievers, output parsers
- **ChromaDB over Qdrant**: Zero-config startup for demo/development
- **MCP + REST dual mode**: Same StateGraph, two thin adapters
- **AST-aware chunking**: tree-sitter for language-aware code splitting in RAG

## Development

```bash
# Install
uv sync

# Run API server
uv run code-review-agent --mode api

# Run MCP server
uv run code-review-agent --mode mcp

# Tests
uv run pytest

# Lint
uv run ruff check src/
```

## Implementation Phases

See `PLAN.md` for the complete 8-phase implementation plan.
The current phase status is tracked there.
