FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[agent,api]"
ENV PORT=8080
CMD ["sh", "-c", "uvicorn agent_adk_gcp.api:app --host 0.0.0.0 --port ${PORT}"]
