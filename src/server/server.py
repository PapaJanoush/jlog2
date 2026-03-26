# TODO temporary import fix
import sys
import pathlib

print(sys.path)
sys.path.append(str(pathlib.Path(__file__).parent.parent))
sys.path.append(str(pathlib.Path(__file__).parent.parent.parent))
print(sys.path)

import flask
import threading
from multiprocessing import Process
from flask import request
import jlogfile
import os
import src.applog
from src.applog import log
import time

template_dir = str(os.path.join(pathlib.Path(__file__).parent.parent, "client"))
print(template_dir)
app = flask.Flask("jlog server", template_folder=template_dir)

server_active = False
print(threading.get_ident())
jlog: jlogfile.JLogFile | None = None


@app.get("/")
def servewebsite():
    return flask.render_template("interface.html")


@app.post("/logs")
def insert_log():
    # assert(server_active)
    form = request.form
    log(0, str(form))
    assert isinstance(form, dict)
    text: str = form["text"]
    assert isinstance(text, str)
    started: time.struct_time = time.strptime(
        form["datetime_started"], "%Y-%m-%dT%H:%M:%SZ"
    )
    duration: float = float(form["duration_sec"])
    assert isinstance(started, time.struct_time) and duration > 0
    ended: float = duration + time.mktime(started)
    now: float = time.time()
    assert isinstance(started, time.struct_time)
    assert now > ended
    assert ended > time.mktime(started)
    # TODO continue the code from here on
    entry = jlog.insert_log(text, started, duration)
    if not isinstance(entry, jlogfile.LogEntry):
        return flask.Response("could not inserted", 500)
    form = entry.json()
    return flask.Response(form)


# TODO i am not sure if the current setup allows for the server to be spawned after it has been shut down
@app.get("/nextlog", defaults={"id": None})
@app.get("/nextlog/<int:id>")
def nextlog(id: int | None = None):
    print(threading.get_ident())
    try:
        assert id is None or type(id) is int
        assert jlog is not None
        ascending = False
        minid = None
        if isinstance(id, int):
            minid = id + 1
            ascending = True
        logs = jlog.get_logs_by(
            commit_order=jlogfile.IntRange(minid, None), limit=1, ascending=ascending
        )
        assert len(logs) == 1
        return flask.Response(logs[0].json(), content_type="application/json")
    except Exception as e:
        print(e)
        return flask.Response(status=418)


# if the id is none we return the logs with the samllest commit order
@app.get("/prevlog", defaults={"id": None})
@app.get("/prevlog/<int:id>")
def prevlog(id: int | None = None):
    print(threading.get_ident())
    try:
        assert id is None or type(id) is int
        assert jlog is not None
        maxid = None
        ascending = True
        if isinstance(id, int):
            maxid = id - 1
            ascending = False
        logs = jlog.get_logs_by(
            commit_order=jlogfile.IntRange(None, maxid), limit=1, ascending=ascending
        )
        assert len(logs) == 1
        return flask.Response(logs[0].json(), content_type="application/json")
    except Exception as e:
        print(e)
        return flask.Response(status=418)


server = Process(target=app.run)
server_active = False


def start_server(host, port, jlog_: jlogfile.JLogFile):
    global server_active
    assert server_active
    server_active = True
    global server, jlog
    jlog = jlog_
    server = Process(target=app.run)
    server.start()


def shut_down_server():
    global server, jlog
    jlog.close()
    server = Process(target=app.run)


if __name__ == "__main__":
    import src.filemanager
    import os

    abspath = os.path.abspath(sys.argv[1])
    grant, err = src.filemanager.grant_open(abspath, "r+")
    if not isinstance(grant, src.filemanager.open_grant):
        log(0, "the open grant was not granted")
        exit(1)
    with grant:
        jlog = jlogfile.open_file(grant)
        if not isinstance(jlog, jlogfile.JLogFile):
            log(0, "jlogfile could not be opend")
            exit(1)
    # TODOD threaded = FALSe is a "ducktape fix" so that the server is started in the same thread as the thread that the database connection was created in
    # maybe there are better ways to optimize this in the future
    app.run(threaded=False)
