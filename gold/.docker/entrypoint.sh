#!/bin/sh
# Entrypoint script to configure Qwen CLI at runtime

# Generate Qwen settings.json with the API key from environment
if [ -n "$QWEN_API_KEY" ]; then
  mkdir -p /home/appuser/.qwen
  cat > /home/appuser/.qwen/settings.json <<EOF
{
  "security": {
    "auth": {
      "selectedType": "openai"
    }
  },
  "modelProviders": {
    "openai": [
      {
        "id": "qwen-max",
        "name": "Qwen Max",
        "baseUrl": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "envKey": "QWEN_API_KEY"
      }
    ]
  },
  "env": {
    "QWEN_API_KEY": "$QWEN_API_KEY"
  },
  "model": {
    "name": "qwen-max"
  }
}
EOF
  chown -R appuser:appuser /home/appuser/.qwen
  echo "✓ Qwen CLI configured with API key"
else
  echo "⚠ WARNING: QWEN_API_KEY not set. Qwen CLI will not work."
fi

# Run the main command
exec "$@"
