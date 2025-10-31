INSERT INTO TABLE Logs(text, date_started, duration, commit_oder) (VALUES (?,?,?) JOIN SELECT max(commit_order) FROM Logs RETURNING text, date_starter, duration, commit_order, rowid)
