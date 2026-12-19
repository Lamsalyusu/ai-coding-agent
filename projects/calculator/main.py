import sys

from pkg.calculator import Calculator
from pkg.render import Renderer


def main():
    calculator = Calculator()
    renderer = Renderer()

    if len(sys.argv) <= 1:
        print("Calculator App")
        print('Usage: python main.py "<expression>"')
        print('Example: python main.py "3 + 5"')
        return

    # If invoked as python main.py "3 + 5", sys.argv[1] is already "3 + 5".
    # But if someone runs python main.py 3 + 5 without quotes, sys.argv has multiple args.
    if len(sys.argv) == 2:
        expression = sys.argv[1]
    else:
        expression = " ".join(sys.argv[1:])
    
    # Strip leading/trailing quote characters if present (in case shell passes literal quotes or similar issues)
    expression = expression.strip('"\'')

    try:
        result = calculator.evaluate(expression)
        if result is not None:
            print(renderer.render(expression, result))
        else:
            print("Error: Expression is empty or contains only whitespace.")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
