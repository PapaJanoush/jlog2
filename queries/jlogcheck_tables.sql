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
WITH 
all_tables AS (SELECT * FROM sqlite_master WHERE type = 'table')
SELECT 
    l.tbl_name as tbl_name, 
    CASE WHEN r.sql = l.sql THEN true ELSE false END as found, 
    CASE WHEN r.sql = l.sql THEN 'success' ELSE ('could not find: ' + l.tbl_name) END as message
    FROM all_tables as l RIGHT OUTER JOIN needed_tables as r ON l.sql = r.sql AND l.tbl_name = r.tbl_name
;


WITH 
all_tables AS (SELECT * FROM sqlite_master WHERE type = 'table')
SELECT * FROM all_tables as l RIGHT OUTER JOIN needed_tables as r ON l.sql = r.sql AND l.tbl_name = r.tbl_name;