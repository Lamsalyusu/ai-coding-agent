import os
from google.genai import types
def edit_file(working_directory,file_path,old,new):
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(os.path.join(working_directory,file_path))

    if not abs_file_path.startswith(abs_working_dir):
        return f'Error: "{file_path} is not within the working dir'

    if not os.path.isfile(abs_file_path):
        return f"Error: {file_path} is not a file"
    
    with open(abs_file_path, "r") as file:
        content = file.read()
    
    old_count =content.count(old)
    if old_count==0 :
        return f"Error: text not found in the file"
    if old_count>1:
        return f"Error: Text appears {old_count} times,include more surrounding lines so its uniques"

    content = content.replace(old,new)

    with open(abs_file_path,"w") as wf:
        wf.write(content)
    return f"Successfully edited {file_path}"

schema_edit_file = types.FunctionDeclaration(
    name="edit_file",
    description="Replaces one exact snippet of text in a file with new text, constrained to the working directory. The old text must appear exactly once in the file.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file, from the working directory.",
            ),
            "old": types.Schema(
                type=types.Type.STRING,
                description="The exact text to find. Must appear exactly once; include surrounding lines if needed to make it unique.",
            ),
            "new": types.Schema(
                type=types.Type.STRING,
                description="The text to replace it with.",
            ),
        },
        required=["file_path", "old", "new"],
    ),
)
