#!/usr/bin/env bash
# Code Review Agent 演示脚本
#
# 用法:
#   REPO=owner/repo PR_NUMBER=123 ./scripts/demo.sh
#
# 需要: DEEPSEEK_API_KEY（.env 或环境变量）；GITHUB_TOKEN 用于真实提交（可选）
set -euo pipefail

REPO="${REPO:-owner/repo}"
PR_NUMBER="${PR_NUMBER:-1}"
PORT="${PORT:-8000}"
BASE="http://localhost:${PORT}/api/v1"

echo "===== Code Review Agent 演示 ====="
echo ""

echo "--- [1/4] 环境检查 ---"
if [ -z "${DEEPSEEK_API_KEY:-}" ]; then
  echo "警告: DEEPSEEK_API_KEY 未设置（请在 .env 或环境变量中配置）"
else
  echo "DEEPSEEK_API_KEY: 已设置"
fi
if [ -z "${GITHUB_TOKEN:-}" ]; then
  echo "提示: GITHUB_TOKEN 未设置（仅本地审查，不提交到 GitHub）"
else
  echo "GITHUB_TOKEN: 已设置"
fi

echo ""
echo "--- [2/4] 启动 API Server ---"
uv run code-review-agent --mode api --port "$PORT" &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT
sleep 3
echo "API Server 已启动: $BASE"

echo ""
echo "--- [3/4] 基础接口 ---"
echo ">> GET /health"
curl -s "$BASE/health"
echo ""
echo ">> GET /skills"
curl -s "$BASE/skills"
echo ""

echo ""
echo "--- [4/4] SSE 流式审查 PR: $REPO#$PR_NUMBER ---"
echo ">> POST /reviews（SSE 流式输出进度）"
curl -N -s -X POST "$BASE/reviews" \
  -H "Content-Type: application/json" \
  -d "{\"repo_full_name\":\"$REPO\",\"pr_number\":$PR_NUMBER}"
echo ""

echo ""
echo "===== MCP 模式（被 Claude Code 调用） ====="
echo "  claude mcp add code-review-agent -- code-review-agent --mode mcp"
echo "  之后在 Claude Code 中即可调用 review_pr / list_skills / search_codebase 等工具"
