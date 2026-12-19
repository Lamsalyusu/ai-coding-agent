import os
from google.genai import types

def write_file(working_directory,file_path,contents):
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(os.path.join(working_directory,file_path))

    if not abs_file_path.startswith(abs_working_dir):
        return f'Error: "{file_path} is not within the working dir'

    parent_dir = os.path.dirname(abs_file_path)
    if not os.path.isdir(parent_dir):
        try:
            os.makedirs(parent_dir)
        except Exception as e:
            return f'couldnot create parent dirs: {parent_dir} = {e}'

    # if not os.path.isfile(abs_file_path):
        # pass
        # os.makedir
        # parent_dir = os.path.dirname(abs_file_path)
        # return f"Error: {file_path} is not in the working dir"
    try:
        with open (abs_file_path,"w") as f:
            f.write(contents)
        return (f"successfully wrote {contents} to {file_path}")
    except Exception as e:
        return f"coundnot write to {contents} to {file_path}, {e}"

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Overwrites or writes to a new filesif it doesnot exists (and creates required parent dirs safely) constrained to the current working directory",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file to write",
            ),
            "contents": types.Schema(
                type=types.Type.STRING,
                description="The contents to write to the file as a string",
            ),
        },
    ),
)