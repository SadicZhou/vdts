FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY shared/ ./shared/
COPY services/ ./services/
CMD ["python", "-m", "services.data-collection-agent.main"]
