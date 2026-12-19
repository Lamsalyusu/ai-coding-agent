class Operation:
    def __init__(self, symbol, precedence, func):
        self.symbol = symbol
        self.precedence = precedence
        self.func = func

    def apply(self, a, b):
        return self.func(a, b)


def _divide(a, b):
    if b == 0:
        raise ZeroDivisionError("division by zero")
    return a / b


class Calculator:
    def __init__(self):
        self.operations = {
            "+": Operation("+", 1, lambda a, b: a + b),
            "-": Operation("-", 1, lambda a, b: a - b),
            "*": Operation("*", 2, lambda a, b: a * b),
            "/": Operation("/", 2, _divide),
        }
        self.history = []

    def evaluate(self, expression):
        if not expression or expression.isspace():
            return None
        tokens = expression.strip().split()
        result = self._evaluate_infix(tokens)
        self.history.append((expression, result))
        return result

    def _evaluate_infix(self, tokens):
        values = []
        operators = []

        for token in tokens:
            if token in self.operations:
                while (
                    operators
                    and self.operations[operators[-1]].precedence
                    >= self.operations[token].precedence
                ):
                    self._apply_operator(operators, values)
                operators.append(token)
            else:
                try:
                    values.append(float(token))
                except ValueError:
                    raise ValueError(f"invalid token: {token}")

        while operators:
            self._apply_operator(operators, values)

        if len(values) != 1:
            raise ValueError("invalid expression")
        return values[0]

    def _apply_operator(self, operators, values):
        if len(values) < 2:
            raise ValueError("not enough operands")
        operation = self.operations[operators.pop()]
        b = values.pop()
        a = values.pop()
        values.append(operation.apply(a, b))
