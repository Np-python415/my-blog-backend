# 生产环境：FastAPI 博客 API
FROM python:3.11-slim

WORKDIR /app

# 依赖安装（使用清华镜像加速）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple

# 生产环境
ENV ENV=production

# 应用代码（.dockerignore 已排除 .venv、__pycache__ 等）
# 生产环境需通过环境变量提供 DATABASE_URL、ALLOWED_ORIGINS
COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
