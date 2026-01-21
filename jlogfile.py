from io import *
import io
import os 
from applog import log
import applog
import sqlite3
from typing import Literal
import time

NEWEST_JLOG_VERSION = "2.1"

INFO_TABLE_VERSION_KEY = "version"
#TODO time has been changed to datetime
INFO_TABLE_TIME_UPDATED_TO_2_1_VERSION_KEY = "datetime_updated_to_2.1"
INFO_TABLE_TIME_CREATED_KEY = 'datetime_created'

#returns
#True if it is a valid file in the newest version
#False if it not a valid jlog file
#string with the jlog file if it is a VALID jlog file in the older version
def check_valid_jlog_file_newest_version(f : sqlite3.Cursor) -> bool|str:
    try:
        table_check_query1 = """
    CREATE TEMP TABLE needed_tables (
        type TEXT,
        name TEXT,
        tbl_name TEXT,
        rootpage integer,
        sql TEXT
    );
    INSERT INTO needed_tables VALUES 
        ('table','INFO','INFO',2,'CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT)'),
        ('table','Logs','Logs',4,'CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE)'),
        ('table','Labels','Labels',6,'CREATE TABLE Labels(name TEXT, description TEXT)'),
        ('table','labeling','labeling',7,'CREATE TABLE labeling(Log REFERENCES Logs, label REFERENCES Labels)')
    ;
    """
        table_check_query2 = """
    WITH 
    all_tables AS (SELECT * FROM sqlite_master WHERE type = 'table')
    SELECT 
        r.tbl_name as tbl_name, 
        CASE WHEN r.sql = l.sql THEN true ELSE false END as found, 
        CASE WHEN r.sql = l.sql THEN 'success' ELSE ('could not find: ' || r.tbl_name) END as message
        FROM all_tables as l RIGHT OUTER JOIN needed_tables as r ON l.sql = r.sql AND l.tbl_name = r.tbl_name
    ;
    """
        table_checks = f.executescript(table_check_query1).execute(table_check_query2).fetchall()
        no_errors = True
        for table_check in table_checks:
            if table_check[1] != True:
                log(0, f"ERROR: the table {table_check[0]} could not be found")        
                no_errors = False
        if no_errors == False:
            return False
        INFO_entries = f.execute("SELECT * FROM INFO").fetchall()
        VERSION_ENTRY_NAME = "version"
        NEWEST_VERSION = "2.1"
        expected_endtries = [("filetype", "jlog file"), (VERSION_ENTRY_NAME, NEWEST_VERSION), ("description", "a file to write down text")]
        if(len(INFO_entries) < len(expected_endtries)):
            log(0, f"error in check_valid_jlog_file: we have {len(expected_endtries)} expected entries that need to be present in the jlog file but there where only {len(INFO_entries)} entries in the INFO table of the file")
            return False

        #IMPORTANT STATE VARIABLE DONT FORGET IT WHEN DOING CHANGES
        ok = True
        file_version = None

        for i in range(0, len(expected_endtries)):
            if(INFO_entries[i][0] ==  VERSION_ENTRY_NAME):
                file_version = INFO_entries[i][1]
                log(0, f"the file says its version is: {file_version}")
                if(file_version != NEWEST_VERSION):
                    log(0, f"the version is not the NEWEST ONE which is: {NEWEST_VERSION}!")
                    ok = False
            if(INFO_entries[i] != expected_endtries[i]):
                log(0,f"error expected the {i}th entry in the databases INFO table of the file to be: {expected_endtries[i]} but instead it was {INFO_entries[i]}")
                ok = False

        if not ok:
            return False
        return True
    except Exception as e:
        log(0, "ERROR while checking if valid jlogfile")
        log(0,e)
        raise e


#see https://strftime.org/ documentation
__time_UTC_jlog2_0_scheme =  "%S:%M:%H:%d:%m:%Y UTC" # according to the documentation this string constant in length! wich is usefull for reading values!

def __time_UTC_jlog2_0_format(time : time.struct_time = time.gmtime()) -> str:
    return time.strftime(__time_UTC_jlog2_0_scheme, time)

def __jlog2_0_format_time_UTC(time_str):
    return time.strptime(time_str, __time_UTC_jlog2_0_scheme)

__time_UTC_jlog2_1_scheme = "%Y-%m-%dT%H:%M:%SZ" # accoding to strftime documentation this string is of constant length !

def __time_UTC_jlog2_1_format(current_time : time.struct_time = time.gmtime()):
    #implemented according to the following standard
    #YYYY-MM-DDThh:mm:ssZ 
    #see: https://www.w3.org/TR/NOTE-datetime
    return time.strftime(__time_UTC_jlog2_1_scheme, current_time)

def __jlog2_1_format_time_UTC(time_str : str):
    return time.strptime(time_str, __time_UTC_jlog2_1_scheme)

class opend_file:
    def __init__(self, fd, abspath):
        self.fd = fd 
        self.absolutepath = abspath 

    def open(fullpath, mode):
        fullpath = os.path.abspath(fullpath)
        fd = io.open(fullpath, mode)
        return opend_file(fd, fullpath)

def update_v0_to_v1_nochecks(file : opend_file):
    try:
        with sqlite3.connect(file.absolutepath) as conn:
            #TODO update INFO table
            conn.execute("BEGIN TRANSACTION EXCLUSIVE")
            cur_time : str = __time_UTC_jlog2_1_format()
            # update version number and store when the version was updated
            conn.execute("UPDATE INFO SET value = ? WHERE key = ?", (NEWEST_JLOG_VERSION, INFO_TABLE_VERSION_KEY, ))
            #TODO ensure that this key is NOT inside of the version2.0 file
            conn.execute("INSERT INTO INFO(key, value) VALUES (?,?);", (INFO_TABLE_TIME_UPDATED_TO_2_1_VERSION_KEY, cur_time))
            # rename the "date_created" attribute to "time_created"
            _, time_created_old_format = conn.execute("SELECT * FROM INFO WHERE key = ?", ('date_created'))
            conn.execute("DELETE FROM INFO WHERE key = 'date_created'")
            #TODO ensure that this key is NOT inside of the version2.0 file
            tm = __jlog2_0_format_time_UTC(time_created_old_format)
            time_created_new_format = __time_UTC_jlog2_1_format(tm)
            _tm = __jlog2_1_format_time_UTC(time_created_new_format)
            if(tm != _tm):
                raise Exception(f"TIME FORMAT ISSUE: {time_created_old_format} != {time_created_new_format}")
            conn.execute("INSERT INTO INFO(key, value) VALUES(?, ?)", (INFO_TABLE_TIME_CREATED_KEY, time_created_new_format))

            #TODO update Log table
            #TODO commit_order now has a unique constraint
            old_commit_order_name = "old_commit_order_" + __time_UTC_jlog2_1_format()
            #TODO check for injection potential
            conn.executescript(
                f"ALTER TABLE Logs RENAME COLUMN commit_order TO {old_commit_order_name};"
                "ALTER TABLE Logs ADD COLUMN commit_order INTEGER NOT NULL UNIQUE;")
            #TODO update the values
            #this may fail if the unique constraint is violated
            #TODO new format for the time: 
            conn.executescript(""
                f"UPDATE Logs SET commit_order = {old_commit_order_name}, time_started = strftime(time_started, substr(15, 4) || '-' || substr(time_started, 12,2) || '-' || substr(time_started, 9,2) || 'T' || substr(time_started, 6, 2) || ':' || substr(time_started, 3, 2) ||':'|| substr(time_started, 0, 2))")
            #TODO update Labels and labeling table if they exist?
            old_labels_name = "old_labels_" + __time_UTC_jlog2_1_format()
            # TODO security checks
            conn.executescript("" \
            f"ALTER TABLE Labels RENAME TO {old_labels_name}"
            "CREATE TABLE Labels(name TEXT, description TEXT, UNIQUE(name, desscription));"
            )
                #TODO this is not yet said in the documentation of the 2_1 format but it is a good idea to make the combination of name and description of a label unique
    except Exception as e:
        log(0, f"ERROR WHILE UPDATIONG FILE FROM VERSION 2.0 to version 2.1: {e}")

def update_v0_to_v1(file : opend_file):
    #TODO check that the file is in a absoluteley CORRECT FILE FORMAT, no checks should be skipped
    # TODO translate the database to new format
    # TODO  check that it is valid in the newest format
    
#returns None if the file is not in one of the versions between v0 untill the newest version of jlog version 2
def determine_version_v0_till_newest(f : opend_file) -> str | None:
    with sqlite3.connect(f.absolutepath) as conn:
    #TODO verify that this is actually checking if the connection opend successfully 
        if conn.Error:
            log(0, f"could not oppen sqlite3 database. Error: {conn.Error}")
            #TODO does the connection still get closed now?
            return
        #TODO perhaps we should check first if the INFO table exists and is in the right scheme
        try:
            versionentrys =  conn.execute("SELECT * FROM INFO WHERE key = ?", (INFO_TABLE_VERSION_KEY)).fetchall()
        except Exception as e :
            log(0, f"there was a error while trying to read the version from the INFO table: {e}")
            #TODO same isse here does the connection get closed properly
            return
        if(len(versionentrys) != 1):
            log(0, f"the ammount of entrys retrieved by the query that is supposed to read the version number was not 1 but was {len(versionentrys)}")
            return 
        assert(versionentrys[0] == INFO_TABLE_VERSION_KEY)
        return versionentrys[1]

def determine_version(file :  opend_file) -> str | None:
    version = determine_version_v0_till_newest(file)
    return version

#TODO
def __init_empty_sqlite_jlog_file(f : sqlite3.Connection):
    try:
        entries = f.execute("SELECT * FROM sqlite_master").fetchall()
        if(len(entries) > 0):
            log(0, "ERROR in init empty jlog file jlog file is not actually empty")
            return False
        f.executescript("""
            CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT);
            INSERT INTO INFO (key, value) VALUES 
                ("filetype", "jlog file"),
                ("version", "2.0"), 
                ("description", "a file to write down text");
            CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE);
            CREATE TABLE Labels(name TEXT, description TEXT);
            CREATE TABLE labeling(Log REFERENCES Logs, label REFERENCES Labels);
            """)
        #TODO instead of using a key named date_created the version 2.1 uses a key time_created
        f.execute("INSERT INTO INFO (key, value) VALUES ('date_created', ?)", (__time_UTC_jlog2_0_format(),))
        f.commit()
        success = check_valid_jlog_file_newest_version(f)
        if not success:
            log(0, "UNEXCpeCTED ERROR: tryed to initialize a jlog file but after initialization the check if the file is correct did not pass :(")
        return success
    except Exception as e:
        log(0, "Exception occured in init_empty_jlog_file: " + str(e))
        log(0, f"the file that you have to delete is called: {f} and has to be removed manually because this appliation does not remove files automatically")
        return False
    
def create_file(path):
    try:
        f = sqlite3.connect(path)
        tables = f.execute("SELECT * FROM sqlite_master").fetchall()
        if(tables):
            log(0, "cant create file because the file is not empty")
            for table in tables:
                log(1, str(table))
            return False
        success = __init_empty_sqlite_jlog_file(f)
        if not success:
            log(0, "something went wrong in init_empty_jlog_file in create_file")
            return False
        f.close()
        return True
    except Exception as e:
        log(0,e)
        return False
    


class LogEntry:
        def __init__(self, text, time_started, duration_sec : float, commit_order, row_ID):
            self.text : str = text
            self.time_started : str = time_started
            self.duration_sec : float = duration_sec
            self.commit_order : int = commit_order
            self.row_ID : int = row_ID

        def __str__(self):
            return f"Jlog 2.0 Log entry: text: {self.text} time_started: {self.time_started} duration: {self.duration_sec} commit_order: {self.commit_order} rowID: {self.row_ID}\n"

class Label:
        def __init__(self, name, description, rowID):
            self.name = name
            self.description = description
            self.row_ID = rowID

        def __str__(self):
            return f"Jlog 2.0 Label entry: text: {self.name} description: {self.description} rowID: {self.row_ID}"


class ValueRange: 
    def __init__(self, value):
        self.max = self.min = value
    def __init__(self, min, max):
        if(type(min) != type(max)):
            raise TypeError("error in valuerange: the type of min is not the same as the type fo max")
        self.max = max
        self.min = min

def fetch_exactly_one(cur : sqlite3.Cursor):
    all = cur.fetchall()
    if(len(all) == 0):
        raise Exception("0 rows fetched from query")
    if(len(all) > 1):
        raise Exception("more than 1 row returned from fetch: " + str(all))
    return all[0]

class JLogFile:
    def __init__(self, path):
        f = sqlite3.connect(path)
        valid = check_valid_jlog_file_newest_version(f)
        if(not valid):
            log(0, f"file on {path} is not a valid jlog 2 file VERSION: {NEWEST_JLOG_VERSION}")
            raise Exception("not a jlog file in the newest version")
        self.f = f

    def insert_log(self, text : str, time_started_t : time.struct_time, duration : float) -> LogEntry| Literal[False]:
        try:
            time_started = __time_UTC_jlog2_0_format(time_started_t)
            logentry = self.f.execute("""
            INSERT INTO Logs(text, time_started, duration_sec, commit_order) 
            VALUES (?,?,?, (CASE WHEN (SELECT max(commit_order) FROM Logs) IS NULL THEN 0 ELSE (SELECT max(commit_order) + 1 FROM Logs) END))
            RETURNING text, time_started, duration_sec, commit_order, rowID""", (text, time_started, duration)).fetchall()
            if(len(logentry) == 0):
                log(0, "failed to insert log")
                self.f.rollback()
                return False
            if(len(logentry) > 1):
                log(0, "ERROR, excpected only one log to be inserted\n")
                self.f.rollback()
                return False
            logentry = logentry[0]
            self.f.commit()
            return LogEntry(logentry[0], logentry[1], logentry[2], logentry[3], logentry[4])
        except Exception as e:
            log(0, "An Error occured while trying to insert a log: " + str(e.with_traceback()))
            return False
        
    def get_log_by(text : str|None| Literal[False] = False, time_started : str|None|Literal[False]  = False, duration : ValueRange| float | Literal[False] = False, commit_order : ValueRange | int | Literal[False] = False , rowID : ValueRange | int | Literal[False] = False):
        if():
            #TODO implement
            pass
    

    def create_label(self, name, description) -> Label|Literal[False]:
        try:
            labelentry = self.f.execute("""
            INSERT INTO Labels(name, description) VALUES(?,?) RETURNING rowID,name,description;""", (name, description)).fetchall()
            if(len(labelentry) == 0):
                log(0, "ERROR failed to create label")
                self.f.rollback()
                return False
            if(len(labelentry) > 1):
                log(0, "UNEXPECTED ERROR: created more then one label... Rolling back")
                self.f.rollback()
                return False
            labelentry = labelentry[0]
            self.f.commit()
            return Label(labelentry[1], labelentry[2], labelentry[0])
        except Exception as e:
            log(0, "AN ERROR occured while creating label " + str(e))
            return False
        
    def get_label_by(self, name = False, description = False, rowID : int|Literal[False]  = False) -> Label| Literal[False]:
        try:
            label =  fetch_exactly_one(self.f.execute("SELECT name, description, rowID FROM labels WHERE (name = ? OR ?) AND (description = ? OR ?) AND (rowID = ? OR ?)", (str(name), name == False, str(description), description == False, rowID, rowID == False  )))
            return Label(label[0], label[1], label[2])
        except Exception as e: 
            log(0, "AN ERROROCCURED while gettting a label in get_label_by: " + str(e))
            return False
    
    def label_log(self, log : LogEntry, label: Label) -> bool:
        if(log == None or label == None):
            applog.log(0, "the provided log or label are None... cant label")
            return False
        try:
            labelingentry = self.f.execute("""
            WITH log as (SELECT rowID FROM Logs l WHERE 
                l.text = ? AND 
                l.duration_sec = ? AND 
                l.time_started = ? AND 
                l.commit_order = ? AND 
                l.rowID = ?),
            label as (SELECT rowID FROM Labels g WHERE 
                g.name = ? AND
                g.description = ? AND
                g.rowID = ?)
            INSERT INTO labeling (Log, label) SELECT log.rowID as Log, label.rowID as label FROM log, label RETURNING Log, label, rowID""",
            (log.text,
            log.duration_sec,
            log.time_started, 
            log.commit_order, 
            log.row_ID, 
            label.name, 
            label.description, 
            label.row_ID)).fetchall()
            if(len(labelingentry) == 0):
                applog.log(0, "could not label the provided log with said label\nlog: " + str(log) + "\nlabel: " + str(label))
                self.f.rollback()
                return False
            if(len(labelingentry) > 1):
                applog.log(0, "UNEXCPECTED ERROR more than one entry was labeld.... rolling back\n")
                self.f.rollback()
                return False
            self.f.commit()
            return True
        except Exception  as e:
            applog.log(0, "AN ERROR occured while writing the log " + str(e))



#opens the file at the given path 
# returns a JLogFile if successful a string if the version is not the newest one and None if it is not a jlog file
def open_file(path) -> JLogFile|None:
    try:
        return JLogFile(path)
    except Exception as e:
        log(0, f"a error occured while opening the jlog file: {e}")
        jlog_version = determine_version()
        return jlog_version

if __name__ == "__main__":
    open_file("foo.db")