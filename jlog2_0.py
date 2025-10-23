import sqlite3
import jlogfile as jf

def strlike(a : str, b : str) -> bool:
    blen = len(b)
    alen = len(a)
    if(alen > blen):
        return False
    for i in range(0, alen):
        if(a[i] != b[i]):
            return False
    return True

def removeleadspaces(s: str) -> str:
    for i in range(0, len(s)):
        if(s[i] != ' '):
            return s[i:]

    return ''
def print_help_for_start_menu():
    print("help not implemented yet")

while(True):
    command = input()
    fstwd = command.split(" ")[0]
    if strlike(fstwd, "help"):
        print_help_for_start_menu()
    elif fstwd == "create":
        create_path = removeleadspaces(command[len(fstwd):])
        print("creating a jlgo2 file on: " +  create_path)
        jf.create_file(create_path)
    else:
        print("command not recognized")