# main.py — coding agent over the OpenAI Chat Completions + tools protocol.
#
# LEARNING MAP (read top → bottom once, then follow run_turn):
#   1. Client points at ANY OpenAI-compatible host via base_url (llama.cpp, etc.).
#   2. messages is a growing list: system, user, assistant, tool, assistant, …
#   3. Each turn: model either (a) answers in text, or (b) requests tool_calls.
#   4. For tools: YOU run the function, then append one tool message per call
#      with the matching tool_call_id. That pairing is the protocol's key idea.
#   5. Loop until text-only reply or MAX_ITERATIONS.
#
# Contrast with Gemini (devdevbot): Google uses Content/Part objects and can
# pack multiple function_response parts in one tool message. OpenAI wants
# plain dicts and ONE tool message per tool_call_id.

from __future__ import annotations

import json
import os
import sys
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

from config import (
    LOG_PATH,
    MAX_ITERATIONS,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_MODEL,
    WORKING_DIRECTORY,
)
from prompts import SYSTEM_PROMPT
from tools.dispatch import TOOLS, call_function


def load_settings() -> tuple[str, str, str]:
    # .env overrides config defaults. Local servers often ignore the key but
    # the OpenAI SDK still requires a non-empty api_key string.
    load_dotenv()
    base_url = os.getenv("OPENAI_BASE_URL", OPENAI_BASE_URL)
    api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY)
    model = os.getenv("OPENAI_MODEL", OPENAI_MODEL)
    return base_url, api_key, model


def append_log(text: str) -> None:
    """Cheap transcript for debugging multi-turn tool loops."""
    os.makedirs(os.path.dirname(LOG_PATH) or ".", exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(text.rstrip() + "\n\n")


def parse_tool_arguments(raw: str | None) -> dict[str, Any]:
    # IMPORTANT: OpenAI sends function.arguments as a JSON *string*, not a dict.
    # Local models sometimes emit invalid JSON — we turn that into an error
    # payload instead of crashing the whole agent.
    if not raw:
        return {}
    try:
        val = json.loads(raw)
        return val if isinstance(val, dict) else {}
    except json.JSONDecodeError:
        return {"_parse_error": raw}


def default_verifier(payload: dict) -> bool:
    """
    Optional early-stop heuristic after a successful run_python_file.
    Returns True → "this looked successful enough; stop the agent loop."
    Keep this conservative: wrong early-stops are worse than one extra turn.
    """
    if payload.get("kind") == "run":
        art = payload.get("artifacts") or {}
        return isinstance(art.get("returncode"), int) and art["returncode"] == 0
    return False


def assistant_message_dict(message: Any) -> dict[str, Any]:
    """
    Turn the SDK response object into a plain message dict for history.

    Why this exists: the next chat.completions.create() call must re-send the
    assistant turn *including* tool_calls. If you only store content= text and
    drop tool_calls, the server cannot match your later role=tool messages.
    """
    out: dict[str, Any] = {
        "role": "assistant",
        "content": message.content,  # often None when the model only calls tools
    }
    if message.tool_calls:
        out["tool_calls"] = [
            {
                "id": tc.id,  # opaque id; you must echo it on the tool reply
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    # Keep as string in history (same shape the API returned).
                    "arguments": tc.function.arguments or "{}",
                },
            }
            for tc in message.tool_calls
        ]
    return out


def run_turn(
    client: OpenAI,
    model: str,
    messages: list[dict[str, Any]],
    verbose: bool,
) -> bool:
    """
    One model round-trip.

    Returns:
        True  → keep looping (we just fed tool results; model should continue)
        False → stop (final text answer, empty response, or API failure)
    """
    try:
        # tools=TOOLS advertises callable functions (name + JSON Schema params).
        # tool_choice="auto" lets the model pick tools or answer in prose.
        # ("required" forces a tool call — useful for demos, bad for final answers.)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
    except Exception as exc:  # noqa: BLE001 — show server errors to the user
        print(f"API error: {exc}")
        return False

    if not response.choices:
        if verbose:
            print("Empty response (no choices)")
        return False

    message = response.choices[0].message

    # Always append the assistant turn first (with tool_calls if any).
    messages.append(assistant_message_dict(message))

    if message.content:
        append_log(f"[assistant]\n{message.content}")
    if message.tool_calls:
        names = [tc.function.name for tc in message.tool_calls]
        append_log(f"[tool_calls] {names}")

    # --- Path A: no tools → treat content as the final user-facing answer ---
    if not message.tool_calls:
        text = (message.content or "").strip()
        if text:
            print(text)
        return False  # stop the agent loop

    # --- Path B: execute each tool_call, then continue the loop ------------
    last_payload: dict | None = None
    for tc in message.tool_calls:
        name = tc.function.name
        args = parse_tool_arguments(tc.function.arguments)

        if "_parse_error" in args:
            # Still return a tool message so the model can recover next turn.
            payload = {
                "status": "error",
                "kind": name,
                "details": f"Invalid JSON arguments: {args['_parse_error']!r}",
            }
        else:
            # working_directory is injected here — the model never sets it.
            # That keeps the sandbox root under *our* control, not the LLM's.
            payload = call_function(
                name,
                args,
                working_directory=WORKING_DIRECTORY,
                verbose=verbose,
            )

        last_payload = payload
        if verbose:
            print("TOOL PAYLOAD:", payload)

        # Protocol requirement: one message per tool call, linked by id.
        # content must be a string — we JSON-encode our structured payload.
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(payload, ensure_ascii=False),
            }
        )

    # Soft termination rules (optional; the model may also just stop calling tools).
    if last_payload:
        status = last_payload.get("status")
        kind = last_payload.get("kind")
        # Errors: keep going so the model can try another approach.
        if status == "error":
            return True
        # Write that changed nothing: still allow the model to proceed / explain.
        if status == "noop" and kind == "write":
            return True
        # Successful program run: often a natural place to stop.
        if default_verifier(last_payload):
            return False
    return True  # default: ask the model again with the new tool results


def main() -> None:
    verbose = "--verbose" in sys.argv
    user_args = [a for a in sys.argv[1:] if not a.startswith("--")]

    if not user_args:
        print("DevDevBot (OpenAI-compatible):")
        print('\nUsage: python main.py "your prompt here"')
        print('Example: python main.py "List the files in the workspace"\n')
        print("Env: OPENAI_BASE_URL, OPENAI_API_KEY, OPENAI_MODEL, WORKING_DIRECTORY")
        sys.exit(1)

    base_url, api_key, model = load_settings()
    if verbose:
        print(f"base_url={base_url} model={model} sandbox={WORKING_DIRECTORY}")

    # base_url is the whole trick for llama.cpp: same SDK, different host.
    # Official OpenAI cloud = leave base_url unset (SDK default).
    # Local server   = http://127.0.0.1:8080/v1  (note the /v1 suffix).
    client = OpenAI(base_url=base_url, api_key=api_key)

    user_prompt = " ".join(user_args)

    # Conversation seed. System prompt is a normal message here (not a separate
    # Gemini-style system_instruction field).
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    append_log(f"[user]\n{user_prompt}")

    # Agent loop: each iteration is one LLM call (+ optional tool executions).
    turn = 0
    while turn < MAX_ITERATIONS:
        turn += 1
        if not run_turn(client, model, messages, verbose):
            break

    print(f"Finished after {turn} turn(s).")


if __name__ == "__main__":
    main()
