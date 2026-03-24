# Folder Content Description:
1. tool.py is an executable file. Instructions for its use can be viewed by running python main.py -h.
2. CFG.py stores the functions for generating the CFG graph.
3. pyvis-test.py is used to generate the AST and CFG graph.
4. build.py is used to compile and generate the languages.so file for tree-sitter. The folder already contains the available my-languages.so file for Windows 10.
5. The code folder contains the source code that needs to be statistically analyzed or for generating the CFG graph. The code is divided into different subfolders according to the language. The folder can have multiple subfolders or files other than source code.
The main.py script will automatically filter out the required source code files. 
# Operation Instructions
You can use the command "python main.py -h" to view the usage instructions, as follows: optional arguments:
-h, --help            show this help message and exit
--language LANGUAGE  Programming languages: Python, C#, Java, C++, etc. --dir_or_file DIR_OR_FILE
0 indicates the parsing of a specific code file, while 1 indicates the parsing of all code files within the project file. --load_code_file LOAD_CODE_FILE
Code file path --load_code_dir LOAD_CODE_DIR
Engineering folder path --usage_example USAGE_EXAMPLE
python main.py --language python --dir_or_file 0 --load_code_file test1.py
When there are too many files, you can use the command "python main.py >res.txt" to redirect the output, which will help speed up the running process. 

# Requirements for running environment:
Python version 3.0 or above 
# Requirements for Python libraries:
pyvis >= 0.2.1
tqdm >= 4.62.3
tree-sitter: If your environment is Windows and there are no errors when running, you can skip this step. Otherwise, after deleting my-languagse.so, use python build.py to regenerate this file.
