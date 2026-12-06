FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY requirements-lock.txt ./
COPY src ./src
RUN pip install --no-cache-dir -c requirements-lock.txt . && useradd --uid 10001 --create-home worker
COPY configs ./configs
USER 10001
CMD ["python", "-m", "batch_ml", "--help"]
