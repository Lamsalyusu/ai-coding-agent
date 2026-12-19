import json


class Renderer:
    def render(self, expression, result):
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return json.dumps({"expression": expression, "result": result}, indent=2)
