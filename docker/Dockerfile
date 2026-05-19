FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv \
    git build-essential cmake \
    libsndfile1 alsa-utils \
    curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Clone and build whisper.cpp
RUN git clone --depth 1 https://github.com/ggerganov/whisper.cpp.git /app/whisper.cpp \
    && cd /app/whisper.cpp && make -j$(nproc)

# Download base model
RUN mkdir -p /app/models && \
    curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin \
    -o /app/models/ggml-base.bin

# Copy stack package
COPY . /app/

# Install Python deps
RUN pip install --break-system-packages -e . piper-tts anthropic

CMD ["python3", "-m", "stack.demo"]
