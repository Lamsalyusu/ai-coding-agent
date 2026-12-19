import os
import subprocess
from google.genai import types

def run_python_file(working_directory,file_path:str,args=None):
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(os.path.join(working_directory,file_path))
    if not abs_file_path.startswith(abs_working_dir):
        return f'Error: "{file_path} is not within the working dir'
    if not os.path.isfile(abs_file_path):
        return f'Error: "{file_path} is not a file'
    if not file_path.endswith(".py"):
        return f'Error: "{file_path} is not a python file.'
    
    try:
        # final_args = []
        final_args=["python",file_path]
        if isinstance(args, str):
            args = [args]
        final_args.extend(args or [])
        output = subprocess.run(final_args,cwd = abs_working_dir ,timeout=30,capture_output=True,text=True)
        # return output
        final_string = f""" 
        STDOUT:{output.stdout}
        SRDERR:{output.stderr}
        """ 

        if output.stdout =="" and output.stderr == "":
            final_string = "No output produced"
        if output.returncode != 0:
            final_string += f"process ecited with code {output.returncode}"
        return final_string
    except Exception as e:
        return f'Error: executing Python filr: {e}'



schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs a python file with the python3 interpreter.Accepts additional CLI args as an optional array",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file to run, relative to the working directory.",
            ), 
            "args": types.Schema(
                type=types.Type.ARRAY,
                description="An optional array of strings to be used as the CLI args for the python file",
                items=types.Schema(type=types.Type.STRING),
            ),
        },
    ),
)