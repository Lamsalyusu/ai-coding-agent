from functions.get_files_info import get_files_info, schema_get_file_info
from functions.get_file_contents import get_file_contents, schema_get_file_content
from functions.run_python_file import run_python_file, schema_run_python_file
from functions.write_files import write_file, schema_write_file
from functions.edit_file import edit_file, schema_edit_file
from functions.search_code import search_code, schema_search_code
from functions.get_file_tree import get_file_tree, schema_get_file_tree
from google.genai import types

# the local tools every run gets: name -> python function
function_map = {
    "get_files_info": get_files_info,
    "get_file_contents": get_file_contents,
    "write_file": write_file,
    "run_python_file": run_python_file,
    "edit_file":edit_file,
    "search_code":search_code,
    "get_file_tree":get_file_tree
}

# and their schemas, which tell the model how to call them
tool_declarations = [
    schema_get_file_info,
    schema_get_file_content,
    schema_run_python_file,
    schema_write_file,
    schema_edit_file,
    schema_search_code,
    schema_get_file_tree,
]

def call_function(function_call_part,working_directory,function_map=function_map,verbose=False):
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
