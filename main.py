# main.py — OpenAI-compatible coding agent (llama.cpp, vLLM, cloud OpenAI, …)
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
    load_dotenv()
    base_url = os.getenv("OPENAI_BASE_URL", OPENAI_BASE_URL)
    api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY)
    model = os.getenv("OPENAI_MODEL", OPENAI_MODEL)
    return base_url, api_key, model


def append_log(text: str) -> None:
    os.makedirs(os.path.dirname(LOG_PATH) or ".", exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(text.rstrip() + "\n\n")


def parse_tool_arguments(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        val = json.loads(raw)
        return val if isinstance(val, dict) else {}
    except json.JSONDecodeError:
        return {"_parse_error": raw}


def default_verifier(payload: dict) -> bool:
    if payload.get("kind") == "run":
        art = payload.get("artifacts") or {}
        return isinstance(art.get("returncode"), int) and art["returncode"] == 0
    return False


def assistant_message_dict(message: Any) -> dict[str, Any]:
    """Serialize SDK message for the next request (must include tool_calls)."""
    out: dict[str, Any] = {
        "role": "assistant",
        "content": message.content,
    }
    if message.tool_calls:
        out["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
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
    One model round-trip. Returns True if the agent loop should continue.
    """
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
    except Exception as exc:  # noqa: BLE001
        print(f"API error: {exc}")
        return False

    if not response.choices:
        if verbose:
            print("Empty response (no choices)")
        return False

    message = response.choices[0].message
    messages.append(assistant_message_dict(message))

    if message.content:
        append_log(f"[assistant]\n{message.content}")
    if message.tool_calls:
        names = [tc.function.name for tc in message.tool_calls]
        append_log(f"[tool_calls] {names}")

    if not message.tool_calls:
        text = (message.content or "").strip()
        if text:
            print(text)
        return False

    last_payload: dict | None = None
    for tc in message.tool_calls:
        name = tc.function.name
        args = parse_tool_arguments(tc.function.arguments)
        if "_parse_error" in args:
            payload = {
                "status": "error",
                "kind": name,
                "details": f"Invalid JSON arguments: {args['_parse_error']!r}",
            }
        else:
            payload = call_function(
                name,
                args,
                working_directory=WORKING_DIRECTORY,
                verbose=verbose,
            )

        last_payload = payload
        if verbose:
            print("TOOL PAYLOAD:", payload)

        messages.append(
            {
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(payload, ensure_ascii=False),
            }
        )

    if last_payload:
        status = last_payload.get("status")
        kind = last_payload.get("kind")
        if status == "error":
            return True
        if status == "noop" and kind == "write":
            return True
        if default_verifier(last_payload):
            return False
    return True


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

    client = OpenAI(base_url=base_url, api_key=api_key)
    user_prompt = " ".join(user_args)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    append_log(f"[user]\n{user_prompt}")

    turn = 0
    while turn < MAX_ITERATIONS:
        turn += 1
        if not run_turn(client, model, messages, verbose):
            break

    print(f"Finished after {turn} turn(s).")


if __name__ == "__main__":
    main()
