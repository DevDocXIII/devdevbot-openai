# config.py — knobs for the agent and the OpenAI-compatible endpoint.
#
# Prefer environment variables (see .env.example) over editing this file so you
# can point at llama.cpp vs cloud without touching code.

import os

# Max characters returned by get_file_content (keeps context windows happy).
MAX_CHARS = 10_000

# Hard cap on LLM round-trips. Agents can loop forever without this.
MAX_ITERATIONS = 15

# Filesystem root for tools. The model only sees paths relative to this.
WORKING_DIRECTORY = os.environ.get("WORKING_DIRECTORY", "./workspace")

LOG_PATH = os.environ.get("LOG_PATH", "conversation.log")

# OpenAI-compatible endpoint (llama.cpp, vLLM, Ollama shim, cloud OpenAI, …).
# Must usually end with /v1 for Chat Completions.
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8080/v1")

# Local servers often accept any non-empty string; cloud OpenAI needs a real key.
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "sk-local")

# Must match an id from GET {OPENAI_BASE_URL}/models on your server.
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "local-model")
