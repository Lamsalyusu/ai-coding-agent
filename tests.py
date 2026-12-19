from functions.get_files_info import get_files_info
from functions.get_file_contents import get_file_contents
from functions.write_files import write_file
from functions.run_python_file import run_python_file
def main():
    working_directory = "calculator"
    # roots_contents = get_files_info(working_directory)
    # print(roots_contents)
    # pkg_contents = get_files_info(working_directory,"pkg")
    # print(pkg_contents)
    # pkg_contents = get_files_info(working_directory,"/bin")
    # print(pkg_contents)
    # pkg_contents = get_files_info(working_directory,"../")
    # print(pkg_contents)
    # print(get_file_contents(working_directory,"lorem.txt"))
    # print(get_file_contents(working_directory ,"pkg/calculator.py"))
    # print(get_file_contents(working_directory,"pkg/hmm.txt"))
    # print(write_file(working_directory,"lorem.txt","hello hello"))
    # print(write_file(working_directory,"tmp/morelorem.txt","hello hello hello"))
    # print(run_python_file(working_directory,"main.py"))
    # print(run_python_file(working_directory,"tests.py"))
    # print(run_python_file(working_directory,"../main.py"))
    print(run_python_file(working_directory,"main.py",["3 + 5"]))




main()