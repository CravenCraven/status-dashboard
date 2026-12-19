FROM python:3.15-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY main.py apps.yaml ./
COPY static ./static
CMD ["uv", "run", "fastapi", "run", "main.py"]
