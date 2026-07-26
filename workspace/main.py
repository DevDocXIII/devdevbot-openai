# Sample calculator app — agent sandbox target
import sys
from pkg.calculator import Calculator
from pkg.render import render


def main() -> None:
    if len(sys.argv) <= 1:
        print("Calculator App")
        print('Usage: python main.py "<expression>"')
        print('Example: python main.py "3 + 5"')
        return

    expression = " ".join(sys.argv[1:])
    try:
        result = Calculator().evaluate(expression)
        print(render(expression, result))
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
