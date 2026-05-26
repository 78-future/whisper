FROM python:3.12-slim

WORKDIR /app

# 针对最新的 Debian 系统的换源方式 (加速系统依赖下载)
RUN sed -i 's/deb.debian.org/mirrors.tencent.com/g' /etc/apt/sources.list.d/debian.sources && \
    sed -i 's/security.debian.org/mirrors.tencent.com/g' /etc/apt/sources.list.d/debian.sources

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai

RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# 💡 核心修复：强制 pip 走腾讯云内网镜像源，彻底解决超时问题
RUN pip install --no-cache-dir -r requirements.txt -i https://mirrors.tencent.com/pypi/simple/

COPY . .

RUN mkdir -p /app/data /app/data/uploads /app/data/logs && \
    chmod -R 755 /app/data

EXPOSE 8000

# 注意：需要确保 FastAPI 里有一个 @app.get("/api/v1/ping") 接口
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/ping || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]