from log import log
import sqlite3

def check_valid_jlog_file_v2(f : sqlite3.Cursor):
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
        ('table','Labels','Labels',6,'CREATE TABLE Labels(name TEXT, descripion TEXT)'),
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
        expected_endtries = [("filetype", "jlog file"), ("version", "2.0"), ("description", "a file to write down text")]
        if(len(INFO_entries) != len(expected_endtries)):
            log(0, "error in check_valid_jlog_file")
            return False
        for i in range(0, len(INFO_entries)):
            if(INFO_entries[i] != expected_endtries[i]):
                log(0,"error ....")
                return False
        return True
    except Exception as e:
        log(0, "ERROR while checking if valid jlogfile")
        print(e)
        raise e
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
        return check_valid_jlog_file_v2(f)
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
    


class LogEntry:
        def __init__(self, text, time_started, duration, commit_order, row_ID):
            self.text = text
            self.time_started = time_started
            self.duration = duration
            self.commit_order = commit_order
            self.row_ID = row_ID

        def __str__(self):
            return f"Jlog 2.0 entry: text:{self.text} time_started:{self.time_started} duration: {self.duration} commit_order: {self.commit_order} rowID: {self.row_ID}\n"

class JLogFile:
    def __init__(self, path):
        f = sqlite3.connect(path)
        valid = check_valid_jlog_file_v2(f)
        if(not valid):
            log(0, f"file on {path} is not a valid jlog file v2")
            raise Exception("not a jlog file")
        self.f = f

    def insert_log(self, text : str, time_started : str, duration : float) -> bool:
        try:
            logentry = self.f.execute("""
            INSERT INTO Logs(text, time_started, duration_sec, commit_order) 
            VALUES (?,?,?, (CASE WHEN (SELECT max(commit_order) FROM Logs) IS NULL THEN 0 ELSE (SELECT max(commit_order) + 1 FROM Logs) END))
            RETURNING text, time_started, duration_sec, commit_order, rowID""", (text, time_started, duration)).fetchall()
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
    

def open_file(path):
    return JLogFile(path)

if __name__ == "__main__":
    open_file("foo.db")