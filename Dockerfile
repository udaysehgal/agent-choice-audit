FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY agentchoice ./agentchoice
RUN pip install --no-cache-dir .
COPY data ./data
ENV AGENTCHOICE_DB=/app/data/agentchoice.db
EXPOSE 8000
CMD ["uvicorn", "agentchoice.server:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
