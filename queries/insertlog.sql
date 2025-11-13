INSERT INTO Logs(text, time_started, duration_sec, commit_order) 
VALUES (?,?,?, CASE WHEN (SELECT max(commit_order) FROM Logs) = NULL THEN 0 ELSE (SELECT max(commit_order) FROM Logs))RETURNING text, time_started, duration_sec, commit_order, rowid



INSERT INTO Logs(text, time_started, duration_sec, commit_order) 
VALUES (?,?,?, (CASE WHEN (SELECT max(commit_order) FROM Logs) IS NULL THEN 0 ELSE (SELECT max(commit_order) FROM Logs) END)    )