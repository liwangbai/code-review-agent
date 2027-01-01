# Code Review Agent 容器镜像
FROM python:3.12-slim

# 从官方 uv 镜像复制 uv 二进制
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 复制依赖清单与源码（运行时需要 src/ 与 knowledge/）
COPY pyproject.toml uv.lock ./
COPY src/ src/
COPY knowledge/ knowledge/

# 安装依赖 + 项目本身
RUN uv sync --frozen --no-dev

EXPOSE 8000

# 通过环境变量注入 DEEPSEEK_API_KEY / GITHUB_TOKEN / LANGFUSE_* 等
# ENTRYPOINT 固定启动命令，CMD 是默认模式；运行时可用 --mode review 覆盖
ENTRYPOINT ["uv", "run", "code-review-agent"]
CMD ["--mode", "api", "--host", "0.0.0.0", "--port", "8000"]
