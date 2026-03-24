# Folder Content Description:
1. tool.py is an executable file. Instructions for its use can be viewed by running python tool.py -h.
2. CFG.py stores the functions for generating the CFG graph.
4. build.py is used to compile and generate the languages.so file for tree-sitter. The folder already contains the available my-languages.so file for Windows 10.
5. The code folder contains the source code that needs to be statistically analyzed or for generating the CFG graph. The code is divided into different subfolders according to the language. The folder can have multiple subfolders or files other than source code.
The main.py script will automatically filter out the required source code files. 

# Requirements for running environment:
Python version 3.0 or above 
# Requirements for Python libraries:
pyvis >= 0.2.1
tqdm >= 4.62.3
tree-sitter: If your environment is Windows and there are no errors when running, you can skip this step. Otherwise, after deleting my-languagse.so, use python build.py to regenerate this file.
