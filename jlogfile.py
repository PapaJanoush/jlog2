from applog import log
import applog
import sqlite3
from typing import Literal
import time

NEWEST_JLOG_VERSION = "2.1"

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
    
def __time_UTC_jlog2_0_format(current_time : time.struct_time = time.gmtime()):
    return time.strftime("%S:%M:%H:%d:%m:%Y UTC", current_time)

def __time_UTC_jlog2_1_format(current_time : time.struct_time = time.gmtime()):
    #implemented according to the following standard
    #YYYY-MM-DDThh:mm:ssTZD 
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", current_time)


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
        f.execute("INSERT INTO INFO (key, value) VALUES ('date_created', ?)", (__time_UTC_jlog2_0_format(),))
        f.commit()
        return check_valid_jlog_file_v2_1(f)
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
        valid = check_valid_jlog_file_v2_1(f)
        if(not valid):
            log(0, f"file on {path} is not a valid jlog file v2")
            raise Exception("not a jlog file")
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




def open_file(path) -> JLogFile|None:
    try:
        return JLogFile(path)
    except Exception as e:
        return None

if __name__ == "__main__":
    open_file("foo.db")