from log import log
import sqlite3

def __init_empty_jlog_file(f : sqlite3.Connection):
    f.execute("""
        CREATE TABLE INFO (key TEXT PRIMARY KEY, value TEXT)
        INSERT INTO INFO (("filetype", "jlog file"))
    """)

def create_file(path):
    try:
        f = sqlite3.connect(path)
        tables = f.execute("SELECT * FROM sqlite_master").fetchall()
        if(tables):
            log(0, "cant create file because the file is not empty")
            for table in tables:
                log(1, str(table))
            return False
        __init_empty_jlog_file(f)
        f.close()
        return True
    except Exception as e:
        log(0,e)
        return False
    
def open_file(path):
    try:
        f = sqlite3.connect(path)
        #TODO
        return True
    except Exception as e:
        log(0, e)
        return False