--this method should ony be called if the info table exists
CREATE TABLE needed_INFO_entries(key TEXT PRIMARY KEY, value TEXT);
INSERT INTO needed_INFO_entries (key, value) VALUES 
    ('filetype', 'jlog file'),
    ('version', '2.0'), 
    ('description', 'a file to write down text');