# alpha-garden 量化研究系统
# 构建：docker build -t alpha-garden .
# 运行 demo：docker run --rm alpha-garden
# 运行测试：docker run --rm alpha-garden pytest
# 交互模式：docker run --rm -it alpha-garden bash

FROM python:3.12-slim

WORKDIR /app

# 先只复制依赖文件，利用 Docker 缓存层
COPY pyproject.toml requirements.txt ./

# 安装依赖
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir pytest

# 复制项目代码
COPY alpha_garden ./alpha_garden
COPY examples ./examples
COPY tests ./tests
COPY frontend ./frontend

# 安装项目本身
RUN pip install --no-cache-dir -e .

# 默认运行 demo
CMD ["python", "examples/demo_ma_crossover.py"]
