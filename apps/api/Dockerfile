FROM python:3.14.6-slim
WORKDIR /app
RUN pip install --no-cache-dir uv==0.13.10
COPY pyproject.toml uv.lock ./
COPY apps/api ./apps/api
COPY alembic.ini ./
RUN uv sync --locked --no-dev && useradd --uid 10001 --create-home linkstar \
    && mkdir -p /var/lib/linkstar/files /run/linkstar/secrets \
    && chown -R linkstar:linkstar /var/lib/linkstar /run/linkstar
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER linkstar
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
