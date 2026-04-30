FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install Node.js and npm for Qwen CLI
RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Install Qwen CLI globally
RUN npm install -g @qwen-code/qwen-code@latest

# Create appuser with home directory
RUN useradd -r -m -s /usr/sbin/nologin appuser

# Create Qwen settings directory
RUN mkdir -p /home/appuser/.qwen

COPY . .

# Create default Qwen settings (API key from environment variable)
RUN echo '{"security":{"auth":{"selectedType":"openai"}},"modelProviders":{"openai":[{"id":"qwen-max","name":"Qwen Max","baseUrl":"https://dashscope.aliyuncs.com/compatible-mode/v1","envKey":"QWEN_API_KEY"}]},"env":{},"model":{"name":"qwen-max"}}' > /home/appuser/.qwen/settings.json && chown -R appuser:appuser /home/appuser

RUN chown -R appuser:appuser /app
USER appuser

CMD ["python", "process_tasks.py"]
