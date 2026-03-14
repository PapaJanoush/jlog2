import jlogfile as jfl
from applog import log
import time
import re
import sys
import subprocess
import os
import filemanager as fm


def strlike(a: str, b: str) -> bool:
    blen = len(b)
    alen = len(a)
    if alen == 0:
        return False
    if alen > blen:
        return False
    for i in range(0, alen):
        if a[i] != b[i]:
            return False
    return True


def removeleadspaces(s: str) -> str:
    for i in range(0, len(s)):
        if s[i] != " ":
            return s[i:]

    return ""


def print_help_for_start_menu():
    log(0, "help not implemented yet")


def __curtime_dbformated_v2_0():
    current_time = time.gmtime()
    return time.strftime("%S:%M:%H:%d:%m:%Y UTC", current_time)


def __curtime_dbformated_v2_1():
    current_time = time.gmtime()
    # implemented according to the following standard
    # YYYY-MM-DDThh:mm:ssTZD
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", current_time)


def __empty_text(s: str):
    if len(s) == 0:
        return True
    if re.fullmatch(r"( ,\n)*", s):
        return True
    return False


# executes a text editor that writes the log to a file. then the content of that text file gets read
def __input_text(command: list[str], filepath: str) -> str | Exception:
    # stop the thread until the prcess has been executed
    # TODO ensure that it is an absolute path
    try:
        with fm.grant_open(filepath, "r+")[0]:
            outfile = open(filepath, "w+")
            outfile.close()
            subprocess.run(command)
            outfile = open(filepath, "r")
            ret = outfile.read()
            outfile.close()
            return ret
    except Exception as e:
        return Exception(
            f"a error occured while reading the __input_text from the file: {filepath}. here is more info: {e}"
        )


def jlogfilecli(jf: jfl.JLogFile, labelnames: list[str] = []):
    log(0, "starting jlog file command line interface")
    activelog = None
    activelabels: list[jfl.Label] = []
    for labelname in labelnames:
        label = jf.get_label_by(name=labelname)
        if not label:
            log(0, f"there was a issue when searching for the label {labelname}")
            continue
        activelabels.append(label)
        log(0, f"added label: {labelname}")
    while True:
        print(f"active labels: {activelabels}")
        print(f"active log: {activelog}")
        command = input("type your command:")
        words = command.split(" ")
        if len(words) < 0:
            log(0, "no words found in your command")
            continue
        fstwd = words[0]
        if strlike(fstwd, "quit"):
            log(0, "exiting jlog file")
            return True
        elif fstwd == "log":
            start_time = time.time()
            start_time_str = __curtime_dbformated_v2_0()
            text = __input_text(["nvim", "tmpjlogtext.txt"], "tmpjlogtext.txt")
            if __empty_text(text):
                continue
            end_time = time.time()
            elapsed_time = end_time - start_time
            logentry = jf.insert_log(text, start_time_str, elapsed_time)
            if not logentry:
                log(0, "FAIL")
            else:
                log(0, logentry)
                activelog = logentry
                for label in activelabels:
                    if jf.label_log(logentry, label) == False:
                        log(
                            0,
                            "WARNING: failed to label this log with the following label: "
                            + str(label),
                        )
                log(0, "SUCCESS")
        elif fstwd == "create_label":
            name = input("type in the name of the label: ")
            if __empty_text(name):
                log(0, "Empty name.... aborting")
                continue
            description = input("type in the description of the label: ")
            if __empty_text(description):
                log(0, "Empty description..... aborting")
                continue

            label = jf.create_label(name, description)
            if label == False:
                continue
            description = input("type in the description of the label: ")
            if __empty_text(description):
                log(0, "Empty description..... aborting")
                continue

            label = jf.create_label(name, description)
            if label == False:
                log(0, "could not create label")
                continue
            log(0, label)
            addtolabels = False
            while True:
                addtolabels = input(
                    "type y to add this to the active labels type n to skip: "
                )
                if addtolabels == "y":
                    activelabels += [label]
                    break
                if addtolabels == "n":
                    break
                else:
                    continue
            log(0, "SUCCESS")
        elif fstwd == "active_labels":
            for label in activelabels:
                log(0, label)
        elif fstwd == "active_log":
            log(0, activelog)
        elif fstwd == "labels":
            for label in activelabels:
                log(0, "[ACTIVE LABEL]" + str(label))
            curlabel = jf.get_label_by(rowID=1)
            if curlabel == False:
                # TODO if no label was found on rowID 1 we presume that there are no labels but this does not necessarily have to be
                log(
                    0, "No labels found.... this could also be a bug"
                )  # TODO fix the text once the bug has been fixed
                continue
            while True:
                log(0, "[CURRENT LABEL] " + str(curlabel))
                command1 = input("command> ")
                if command1 == "":
                    continue
                words = command1.split(" ")
                fstwd = words[0]
                if strlike(fstwd, "quit"):
                    log(0, "quit")
                    break
                elif strlike(fstwd, "previous"):
                    newlabel = jf.get_label_by(rowID=curlabel.row_ID - 1)
                    if newlabel == False:
                        # TODO this logic presumes that there are no gaps in the row ids but this may not be given!!!
                        log(0, "no label found before this one")
                        continue
                    curlabel = newlabel
                elif strlike(fstwd, "next"):
                    newlabel = jf.get_label_by(rowID=curlabel.row_ID + 1)
                    if newlabel == False:
                        # TODO this logic presumes that there are no gaps in the row ids but this may not be given!!!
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
            log(0, "input not recognized as valid command")


def main_cli():
    while True:
        command = input("please type your command> ")
        words = command.split(" ")
        if len(words) < 0:
            log(0, "no words found in your command")
            continue
        fstwd = words[0]
        if strlike(fstwd, "help"):
            print_help_for_start_menu()
        if strlike(fstwd, "quit"):
            log(0, "closing application ...")
            exit(0)
            break
        elif fstwd == "create":
            create_path = removeleadspaces(command[len(fstwd) :])
            log(0, "creating a jlog file v2.0 on: " + create_path)
            err = jfl.create_file(create_path)
            if err == None:
                log(0, "SUCCESSFULL: created jlog file v2.0")
            else:
                log(0, "ERROR")
        elif fstwd == "open":
            try:
                grant, err = fm.grant_open(
                    os.path.abspath(removeleadspaces(command[len(fstwd) :])), "r+"
                )
                if not isinstance(grant, fm.open_grant):
                    log(0, f"did not recieve a open grant for the file: {err}")
                    continue
                with grant:
                    f = jfl.open_file(grant)
                    if not f:
                        log(0, "could not open file")
                        continue
                    jlogfilecli(f, [])
            except Exception as e:
                log(0, "ERROR while executing command open" + str(e))
        elif fstwd == "upgrade":
            file2up_abspath = os.path.abspath(removeleadspaces(command[len(fstwd) :]))
            try:
                open(file2up_abspath)
            except Exception as e:
                log(0, "the file you want to upgrade does not seem to exist")
            concent = input(
                f"are you sure you want to check if this is a jlog file and upgrade it if it is not in the newest version?\ntype yes to continue..."
            )
            if concent != "yes":
                continue
            new_file_abspath = os.path.abspath(
                input(
                    "when upgrading a new copy of your file will be created and updated. your curent file should stay intact. you can delete your current file once the update completed successfully. please type in where to create the new file: "
                )
            )
            file2up_lock_grant, err = fm.grant_lock_file(file2up_abspath)
            if not isinstance(file2up_lock_grant, fm.lock_grant):
                log(0, f"ERROR while upgrading: {err}")
                continue
            with file2up_lock_grant:
                version = jfl.determine_version(file2up_lock_grant)
                if version == None:
                    log(
                        0,
                        "the file you want to upgrade does not seem to be a valid jlog file",
                    )
                    continue
                if version == jfl.NEWEST_JLOG_VERSION:
                    log(
                        0,
                        "the file you want to upgrade already is in the latest version",
                    )
                    continue

                new_f = open(new_file_abspath, "xb")
                # TODO is this order ok? first opening the file and then locking it? does fcntl guarantee that it kicked out all other processed if it succeeds?
                new_f_lock_grant, err = fm.grant_lock_file(new_file_abspath)
                if not isinstance(new_f_lock_grant, fm.lock_grant):
                    # TODO do the continue statements still exit through the context manager?
                    log(0, f"ERROR while upgrading: {err}")
                    continue
                with new_f_lock_grant:
                    reserved_current_file = open(file2up_abspath, "rb")
                    while True:
                        chunk = reserved_current_file.read(1024)
                        if not chunk:
                            break
                        new_f.write(chunk)
                    # as a safetey mechanism we close the old file so it cant be accidentally used
                    reserved_current_file.close()
                    new_f.close()
                    err = jfl.upgrade_to_latest_version(new_f_lock_grant)
                    if err:
                        log(0, "ERROR while executing command open: " + str(err))
                    log(0, "updating to new file completed")

    main_cli()


if __name__ == "__main__":
    main_cli()
