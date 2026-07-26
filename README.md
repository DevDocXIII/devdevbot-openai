# DevDevBot (OpenAI-compatible)

A small coding agent that uses the **OpenAI Chat Completions + tools** protocol. Point it at:

- [llama.cpp](https://github.com/ggerganov/llama.cpp) `llama-server`
- vLLM, LocalAI, Ollama’s OpenAI endpoint
- Cloud OpenAI / any other `/v1`-compatible host

This is the **OpenAI-compatible** sibling of the Gemini/`google-genai` class project [`devdevbot`](../devdevbot). Keep both: one demonstrates Google function calling; this one demonstrates portable tool calling against local models.

## Quick start

```bash
cd devdevbot-openai
uv sync
cp .env.example .env
# edit OPENAI_BASE_URL / OPENAI_MODEL to match your server

uv run python main.py "List the files in the workspace"
uv run python main.py --verbose "Read main.py and explain what it does"
```

## llama.cpp checklist

1. Use a **tool-capable** model and a chat template that supports tools (Jinja flags vary by build).
2. Start the server (example):

   ```bash
   llama-server -m your-model.gguf --port 8080
   ```

3. Confirm:

   ```bash
   curl -s http://127.0.0.1:8080/v1/models
   ```

4. Set `OPENAI_MODEL` to the id returned by that endpoint.

## Protocol comparison (Gemini vs this repo)

| Concern | Gemini (`devdevbot`) | This project |
|---------|----------------------|--------------|
| Client | `google.genai` | `openai.OpenAI(base_url=...)` |
| System prompt | `system_instruction` | `role: system` message |
| Tool defs | `FunctionDeclaration` + `Schema` | `tools[].function` + JSON Schema |
| Tool results | Multi-part `function_response` | One `role: tool` message per `tool_call_id` |
| Arguments | map-like objects | JSON **string** → `json.loads` |
| Local models | Cloud Gemini | Any OpenAI-compatible `/v1` |

## Layout

```text
main.py           # agent loop
config.py         # limits, sandbox, endpoint defaults
prompts.py        # system prompt
tools/            # schemas, dispatch, sandbox tools, cache
workspace/        # default sandbox (sample calculator)
tests/            # tool unit tests (no live LLM required)
```

## Tests

```bash
uv run pytest -q
```

## Notes

- Tools are sandboxed under `WORKING_DIRECTORY` (path containment). Executed Python can still access the wider machine—treat the agent as trusted local code.
- Read/list results are cached in-process; **writes clear the cache**.
- File reads are truncated at `MAX_CHARS` (see `config.py`).
