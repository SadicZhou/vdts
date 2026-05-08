FROM python:3.11-slim

WORKDIR /app

# 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 源码
COPY shared/ ./shared/
COPY services/ ./services/

# 默认启动 API 网关（可通过环境变量覆盖）
CMD ["python", "-m", "services.api-gateway.main"]
