# Code Review Agent 容器镜像
FROM python:3.12-slim

# 从官方 uv 镜像复制 uv 二进制
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 安装系统依赖：git（GitPython 克隆仓库需要系统 git 可执行文件）
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制依赖清单与源码（运行时需要 src/ 与 knowledge/）
COPY pyproject.toml uv.lock ./
COPY src/ src/
COPY knowledge/ knowledge/

# 安装依赖 + 项目本身
RUN uv sync --frozen --no-dev

# 预下载 embedding 模型（约 90MB），运行时零下载；换 EMBEDDING_MODEL 时同步改这里
RUN uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

EXPOSE 8000

# 通过环境变量注入 DEEPSEEK_API_KEY / GITHUB_TOKEN / LANGFUSE_* 等
# ENTRYPOINT 固定启动命令，CMD 是默认模式；运行时可用 --mode review 覆盖
ENTRYPOINT ["uv", "run", "code-review-agent"]
CMD ["--mode", "api", "--host", "0.0.0.0", "--port", "8000"]
