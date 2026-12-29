FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY . .
ARG SERVICE
ENV SERVICE=$SERVICE
USER nobody
CMD ["sh", "-c", "uvicorn $SERVICE.main:app --host 0.0.0.0 --port 8000 --no-access-log --no-server-header"]
