#!/bin/sh
set -eu

MODEL="${OLLAMA_MODEL:-llama3.1:8b}"

ollama serve &
SERVER_PID=$!

# Esperar a que el servidor Ollama responda antes de verificar/descargar el modelo.
until ollama list >/dev/null 2>&1; do
  sleep 1
done

if ! ollama list | awk 'NR>1 {print $1}' | grep -Fxq "$MODEL"; then
  ollama pull "$MODEL" || true
fi

wait "$SERVER_PID"
