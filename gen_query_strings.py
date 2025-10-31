import sys
import os

try:
    querydir_path = sys.argv[1]
except:
    querydir_path = "./queries"

try:
    query_string_py_path = sys.argv[2]
except:
    query_string_py_path = "./query_strings.py"

print("current working directory:" + os.getcwd())
for file in os.DirEntry() (querydir_path):
    print(file)