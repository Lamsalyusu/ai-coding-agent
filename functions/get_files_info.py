import os
from google.genai import types
 
def get_files_info(working_directory:str,directory="."):
    abs_working_directory = os.path.abspath(working_directory)
    # abs_directory = ""
    # if directory is None:
    #     # directory = working_directory
    #     abs_directory = os.path.abspath(working_directory)
    # else:
    abs_directory = os.path.abspath(os.path.join(working_directory,directory))
    if not abs_directory.startswith(abs_working_directory):
        return {"error": "Directory is not within the working directory."}

    final_response =""
    contents = os.listdir(abs_directory)
    for content in contents:
        content_path = os.path.join(abs_directory, content)
        is_dir = os.path.isdir(content_path)
        size = os.path.getsize(content_path)
        final_response += f"- {content}: file_size={size} bytes, is_dir = {is_dir}"
    return final_response

# schema_get_file_info = type.FunctionDeclaration(
schema_get_file_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="Directory relative to the working directory.",
            ),
        },
    ),
)