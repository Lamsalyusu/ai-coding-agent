from functions.get_files_info import get_files_info, schema_get_file_info
from functions.get_file_contents import get_file_contents, schema_get_file_content
from functions.run_python_file import run_python_file, schema_run_python_file
from functions.write_files import write_file, schema_write_file
from functions.edit_file import edit_file, schema_edit_file
from functions.search_code import search_code, schema_search_code
from functions.get_file_tree import get_file_tree, schema_get_file_tree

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

def call_function(call,working_directory,function_map=function_map,verbose=False):
    # call has .name and .args (see agent/providers.py); returns the tool's result,
    # which the provider then wraps in its own message format
    if verbose:
        print(f"Calling function:{call.name}({call.args})")
    else:
        print(f" -Calling function: {call.name }")

    func = function_map.get(call.name)
    if func is None:
        return f"Error: Unknown function: {call.name}"
    if call.args is None:
        return f"Error: the arguments for {call.name} were not valid JSON"

    try:
        return func(working_directory,**call.args)
    except Exception as e:
        return f"Error calling {call.name}: {e}"
