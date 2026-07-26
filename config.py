# config.py
import os

MAX_CHARS = 10_000
MAX_ITERATIONS = 15
WORKING_DIRECTORY = os.environ.get("WORKING_DIRECTORY", "./workspace")
LOG_PATH = os.environ.get("LOG_PATH", "conversation.log")

# OpenAI-compatible endpoint (llama.cpp, vLLM, Ollama shim, cloud OpenAI, …)
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8080/v1")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "sk-local")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "local-model")
