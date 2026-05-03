FROM python:3.11-slim
WORKDIR /app
COPY services/worker/app /app/app
CMD ["python", "app/worker.py"]
