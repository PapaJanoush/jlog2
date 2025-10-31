from log import log
import sqlite3

def __check_valid_jlog_file_v2(f):
    entries = f.execute("SELECT * FROM INFO").fetchall()
    expected_endtries = [("filetype", "jlog file"), ("version", "2.0"), ("description", "a file to write down text")]
    if(len(entries) != len(expected_endtries)):
        log(0, "error in check_valid_jlog_file")
        return False
    for i in range(0, len(entries)):
        if(entries[i] != expected_endtries[i]):
            log(0,"error ....")
            return False
    return True

def __init_empty_sqlite_te_jlog_file(f : sqlite3.Connection):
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
            CREATE TABLE Labels(name TEXT, descripion TEXT);
            CREATE TABLE labeling(Log REFERENCES Logs, label REFERENCES Labels);
            """)
        f.commit()
        return __check_valid_jlog_file_v2(f)
    except Exception as e:
        log(0, "Exception occured in init_empty_jlog_file: " + str(e))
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
        success = __init_empty_sqlite_te_jlog_file(f)
        if not success:
            log(0, "something went wrong in init_empty_jlog_file in create_file")
            return False
        f.close()
        return True
    except Exception as e:
        log(0,e)
        return False
    
class JLogFile:
    def __init__(self, path):
        f = sqlite3.connect(path)
        valid = __check_valid_jlog_file_v2(f)
        if(not valid):
            log(0, f"file on {path} is not a valid jlog file v2")
            raise Exception("not a jlog file")
        self.f = f
        return self

    def insert_log(self, text, date_started, duration) -> bool:
        try:
            self.f.execute("""
            INSERT INTO TABLE Logs(text, date_started, duration, commit_oder) 
            (VALUES (?,?,?) JOIN SELECT max(commit_order) FROM Logs RETURNING text, date_starter, duration, commit_order, rowid)
            """, text, date_started, duration)
            return True
        except Exception as e:
            log("An Error occured while trying to insert a log: " + str(e))
            return False


def open_file(path):
    try:
        return JLogFile(path)
    except Exception as e:
        log(0, "Error while trying to open jlog file", e)
        return None