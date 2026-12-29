FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ARG SERVICE
ENV SERVICE=$SERVICE
USER nobody
CMD ["sh", "-c", "uvicorn $SERVICE.main:app --host 0.0.0.0 --port 8000"]
