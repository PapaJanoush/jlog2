/*
Jlogfile verision2.0 specification

a valid jlog file in version 2.0 us a sqlite3 file that contains at least the table INFO and LOGS

the table INFO needs to be a table with two collums of type string
    - the first collummn is named key storing data of type string 
    - the second collumn is named value storing data of type string
    
the table INFO has to contain the following entries encoded in UTF-8
    - key: 'filetype'   value: 'jlog file'
    - key: 'version'    value: '2.0'
    - key: 'description'   value: 'a file to write down text'

LOGS should caputre the following 
    - the text in UTF-8
    - when the log was written
        - duration
        - commit date
        - even if the current time is not avalible you should be able to somewhat know when it wass written by beeing able to see the logs that where inserted before this log
    - author labels / who wrote it 
    - labeling logs
    - 


in version 2.0 the table logs consist of the following entries 
    text: stroing UTF-8 encoded strings 
    time_started: a string storing the UTC time when the writer tarted writing the log
    ----> the format for ect strings is 
        - (minute:hour:day:month:year UTC)
            - the minute string represents a number and can represent the numbers from 0 to 59
            - the hour string represents a number and can represent the numbers from 0 to 23
            - the day string represents a number and 
    duration: a float describing how long it took to write the log in seconds
    commit_order: a sqlite integer that serves both as a UNIQUE identifier for a log and as a indicator in wich order the logs where inserted into the log 
        - when a log gets inserted into the log it should have the id equal to the ammount of logs alreadey in the log
            - so the first log you insert will have the id 0 
            - the seond one will have an id of 1 etc. 
        - due to how we assign the ID's we only allow the latest log to be totally deleted
            - however you should still be able to edit or erase the content to an empty string for previous logs 
        


*/

CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT);
INSERT INTO INFO (key, value) VALUES 
    ('filetype', 'jlog file'),
    ('version', '2.0'), 
    ('description', 'a file to write down text');
CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE);
CREATE TABLE Labels(name TEXT, descripion TEXT);
CREATE TABLE labeling(Log REFERENCES Logs, label REFERENCES Labels);