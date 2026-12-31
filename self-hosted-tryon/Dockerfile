FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/fashn-vton/src

# Python 3.11 from the deadsnakes PPA (Ubuntu 22.04 ships 3.10). CUDA 12.1 / cuDNN 8 unchanged.
RUN apt-get update && apt-get install -y \
    software-properties-common \
    gnupg \
    && add-apt-repository -y ppa:deadsnakes/ppa \
    && apt-get update && apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3.11-dev \
    git \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && python3.11 -m ensurepip --upgrade \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 \
    && python3 --version

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN python3 -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu121 \
    torch torchvision
RUN python3 -m pip install --no-cache-dir -r /app/requirements.txt

RUN git clone https://github.com/fashn-AI/fashn-vton-1.5.git /opt/fashn-vton && \
    python3 -m pip install --no-cache-dir /opt/fashn-vton

COPY app /app/app
COPY .env.example /app/.env.example

RUN mkdir -p /app/outputs /app/weights

EXPOSE 8000

CMD ["python3", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
