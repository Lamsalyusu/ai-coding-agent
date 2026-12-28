from functions.get_files_info import get_files_info
from functions.get_file_contents import get_file_contents
from functions.run_python_file import run_python_file
from functions.write_files import write_file
from functions.edit_file import edit_file
from functions.search_code import search_code
from google.genai import types

function_map = {
    "get_files_info": get_files_info,
    "get_file_contents": get_file_contents,
    "write_file": write_file,
    "run_python_file": run_python_file,
    "edit_file":edit_file,
    "search_code":search_code
}

def call_function(function_call_part,working_directory,verbose=False):
    if verbose:
        print(f"Calling function:{function_call_part.name}({function_call_part.args})")
    else:
        print(f" -Calling function: {function_call_part.name }")

    func = function_map.get(function_call_part.name)
    if func is None:
        return types.Content(
            role="user",
            parts=[
                types.Part.from_function_response(
                    name= function_call_part.name,
                    response={'error': f"Unknown function:{function_call_part.name}"}
                )
            ]
        )

    try:
        result = func(working_directory,**(function_call_part.args or {}))
    except Exception as e:
        result = f"Error calling {function_call_part.name}: {e}"
    return types.Content(
        role="user",
        parts=[
            types.Part.from_function_response(
                name=function_call_part.name,
                response={"result":result}
            )
        ]
    )
