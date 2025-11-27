import jlogfile as jfl
from log import log
import time 
import re

def strlike(a : str, b : str) -> bool:
    blen = len(b)
    alen = len(a)
    if(alen == 0):
        return False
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

def __curtime_UTC():
    current_time = time.gmtime()
    return time.strftime("%S:%M:%H:%d:%m:%Y UTC", current_time)

def __empty_text(s : str):
    if len(s) == 0:
        return True
    if re.fullmatch(r"( ,\n)*", s):
        return True 
    return False

def jlogfilecli(jf : jfl.JLogFile):
    log(0, "starting jlog file command line interface")
    while(True):
        command = input()
        words = command.split(" ")
        if len(words) < 0:
            print("no words found in your command")
            continue
        fstwd = words[0]
        if strlike(fstwd, "quit"):
            log(0, "exiting jlog file")
            return True
        if fstwd == "log":
            start_time = time.time()
            start_time_str = __curtime_UTC()
            text = input("type your text: ")
            if(__empty_text(text)):
                continue
            end_time = time.time()
            elapsed_time = end_time - start_time
            logentry = jf.insert_log(text, start_time_str, elapsed_time)
            if not logentry:
                print("FAIL")
            else:
                print(logentry)
                print("SUCCESS")
        else:
            print("input not recognized as valid command")

while(True):
    command = input()
    words = command.split(" ")
    if len(words) < 0:
        print("no words found in your command")
        continue
    fstwd = words[0]
    if strlike(fstwd, "help"):
        print_help_for_start_menu()
    elif fstwd == "create":
        create_path = removeleadspaces(command[len(fstwd):])
        print("creating a jlog file v2.0 on: " +  create_path)
        success = jfl.create_file(create_path)
        if(success):
            log(0, "SUCCESSFULL: created jlog file v2.0")
        else:
            log(0, "ERROR")
    elif fstwd == "open":
        try:
            f = jfl.open_file(removeleadspaces(command[len(fstwd):]))
            if(not f):
                log(0, "could not open file")
                continue
            jlogfilecli(f)
        except Exception as e:
            raise e
            log(0, "ERROR while executing command open" + str(e))
    else:
        print("command not recognized")