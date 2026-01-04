import jlogfile as jfl
from applog import log
import time 
import re
import sys 
import subprocess
import os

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
    log(0,"help not implemented yet")

def __curtime_dbformated_v2_0():
    current_time = time.gmtime()
    return time.strftime("%S:%M:%H:%d:%m:%Y UTC", current_time)

def __curtime_dbformated_v2_1():
    current_time = time.gmtime()
    #implemented according to the following standard
    #YYYY-MM-DDThh:mm:ssTZD 
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", current_time)


def __empty_text(s : str):
    if len(s) == 0:
        return True
    if re.fullmatch(r"( ,\n)*", s):
        return True 
    return False


#executes a text editor that writes the log to a file. then the content of that text file gets read 
def __input_text(command : list[str], filepath :str):
    # stop the thread until the prcess has been executed
    outfile = open(filepath, "w+")
    outfile.close()
    subprocess.run(command)
    outfile = open(filepath, "r")
    ret = outfile.read()
    outfile.close()
    return ret


def jlogfilecli(jf : jfl.JLogFile, labelnames : list[str]):
    log(0, "starting jlog file command line interface")
    activelog = None
    activelabels : list[jfl.Label] = []
    for labelname in labelnames:
        label= jf.get_label_by(name=labelname)
        if(not label):
            log(0, f"there was a issue when searching for the label {labelname}")
            continue
        activelabels.append(label)
        log(0, f"added label: {labelname}")
    while(True):
        command = input()
        words = command.split(" ")
        if len(words) < 0:
            log(0,"no words found in your command")
            continue
        fstwd = words[0]
        if strlike(fstwd, "quit"):
            log(0, "exiting jlog file")
            return True
        elif fstwd == "log":
            start_time = time.time()
            start_time_str = __curtime_dbformated_v2_0()
            text = __input_text(["nvim",  "tmpjlogtext.txt"], "tmpjlogtext.txt")
            if(__empty_text(text)):
                continue
            end_time = time.time()
            elapsed_time = end_time - start_time
            logentry = jf.insert_log(text, start_time_str, elapsed_time)
            if not logentry:
                log(0,"FAIL")
            else:
                log(0,logentry)
                activelog = logentry
                for label in activelabels:
                    if jf.label_log(logentry, label) == False:
                        log(0, "WARNING: failed to label this log with the following label: " + label)
                log(0,"SUCCESS")
        elif fstwd == "create_label":
            name = input("type in the name of the label: ")
            if(__empty_text(name)):
                log(0, "Empty name.... aborting")
                continue
            description = input("type in the description of the label: ")
            if(__empty_text(description)):
                log(0, "Empty description..... aborting")
                continue
            
            label = jf.create_label(name, description)
            if(label == False):
                log(0, "could not create label")
                continue 
            log(0,label)
            addtolabels = False
            while(True):
                addtolabels = input("type y to add this to the active labels type n to skip: ")
                if(addtolabels == "y"):
                    activelabels += [label]
                    break
                if(addtolabels == "n"):
                    break
                else:
                    continue
            log(0,"SUCCESS")
        elif fstwd == "active_labels":
            for label in activelabels:
                log(0,label)
        elif fstwd == "active_log":
            log(0,activelog)
        elif fstwd == "labels":
            for label in activelabels:
                log(0,"[ACTIVE LABEL]" + str(label))
            curlabel = jf.get_label_by(rowID=1)
            if(curlabel == False):
                #TODO if no label was found on rowID 1 we presume that there are no labels but this does not necessarily have to be
                log(0, "No labels found.... this could also be a bug") #TODO fix the text once the bug has been fixed
                continue
            while(True):
                log(0,"[CURRENT LABEL] " + str(curlabel))
                command1 = input("command> ")
                if command1 == "":
                    continue
                words = command1.split(" ")
                fstwd = words[0]
                if(strlike(fstwd, "quit")):
                    log(0, "quit")
                    break
                elif strlike(fstwd, "previous"):
                    newlabel = jf.get_label_by(rowID=curlabel.row_ID - 1)
                    if(newlabel == False):
                        #TODO this logic presumes that there are no gaps in the row ids but this may not be given!!!
                        log(0, "no label found before this one")
                        continue
                    curlabel = newlabel   
                elif strlike(fstwd, "next"):
                    newlabel = jf.get_label_by(rowID=curlabel.row_ID + 1)
                    if(newlabel == False):
                        #TODO this logic presumes that there are no gaps in the row ids but this may not be given!!!
                        log(0, "no label found after this one")
                        continue
                    curlabel = newlabel
                elif strlike(fstwd, "add"):
                    log(0, "adding the current label to the active labels")
                    if curlabel not in activelabels:
                        activelabels.append(curlabel)
                    else:
                        log(0, "label is already in active labels")
                elif strlike(fstwd, "remove"):
                    log(0, "removing the current label from the active labels")
                    if curlabel in activelabels:
                        activelabels.remove(curlabel)
                    else:
                        log(0, "label is not in active labels")
                else:
                    log(0, "command not recognized: " + str(command))                       
        else:
            log(0,"input not recognized as valid command")


def main():
    filepath = None 
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        log(0, "filepath: " + filepath)
    labels = sys.argv[2:]
    if filepath:
        try:
            f = jfl.open_file(filepath)
            if(not f):
                log(0, "could not open file")
                return
            jlogfilecli(f, labels)
        except Exception as e:
            log(0, "ERROR while executing command open: " + str(e))
        return

    while(True):
        command = input()
        words = command.split(" ")
        if len(words) < 0:
            log(0,"no words found in your command")
            continue
        fstwd = words[0]
        if strlike(fstwd, "help"):
            print_help_for_start_menu()
        if strlike(fstwd, "quit"):
            log(0, "closing application ...")
            exit(0)
            break
        elif fstwd == "create":
            create_path = removeleadspaces(command[len(fstwd):])
            log(0,"creating a jlog file v2.0 on: " +  create_path)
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
                log(0, "ERROR while executing command open" + str(e))
        else:
            log(0,"command not recognized")


if __name__ == "__main__":
    main()