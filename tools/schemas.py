# schemas.py — OpenAI "tools" array (what the model is allowed to call).
#
# Shape (required by Chat Completions):
#   {
#     "type": "function",
#     "function": {
#       "name": "...",
#       "description": "...",   # natural language; models lean on this heavily
#       "parameters": { ... }    # JSON Schema object for the arguments
#     }
#   }
#
# Gemini counterpart (devdevbot): types.FunctionDeclaration + types.Schema.
# Same idea, different type system — here it's just nested dicts.
#
# Tip: descriptions are part of the *prompt*. Vague descriptions → wrong args.

# OpenAI Chat Completions tool definitions (JSON Schema parameters)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_files_info",
            "description": (
                "List files in a directory with sizes, constrained to the working directory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": (
                            "Directory to list, relative to the working directory. "
                            "Use \".\" for the root."
                        ),
                    },
                },
                # directory is optional — default "." is applied in the Python helper
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_file_content",
            "description": (
                "Read file contents constrained to the working directory. "
                "Large files may be truncated."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file, relative to the working directory.",
                    },
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write text to a file within the working directory. "
                "Creates the file if missing; backs up existing content first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path relative to the working directory.",
                    },
                    "content": {
                        "type": "string",
                        "description": "The full text that will be written to the file.",
                    },
                },
                "required": ["file_path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_python_file",
            "description": (
                "Execute a Python file relative to the working directory and return "
                "stdout, stderr, and exit code."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Relative path to the Python file.",
                    },
                    "args": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional command-line arguments.",
                    },
                },
                "required": ["file_path"],
            },
        },
    },
]
