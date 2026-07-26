def render(expression, result) -> str:
    if isinstance(result, float) and result.is_integer():
        result_str = str(int(result))
    else:
        result_str = str(result)

    box_width = max(len(expression), len(result_str)) + 4
    box = [
        "┌" + "─" * box_width + "┐",
        "│" + " " * 2 + expression + " " * (box_width - len(expression) - 2) + "│",
        "│" + " " * box_width + "│",
        "│" + " " * 2 + "=" + " " * (box_width - 3) + "│",
        "│" + " " * box_width + "│",
        "│" + " " * 2 + result_str + " " * (box_width - len(result_str) - 2) + "│",
        "└" + "─" * box_width + "┘",
    ]
    return "\n".join(box)
