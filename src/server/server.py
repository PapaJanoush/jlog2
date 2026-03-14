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

template_dir = str(os.path.join(pathlib.Path(__file__).parent.parent, "client"))
print(template_dir)
app = flask.Flask("jlog server", template_folder=template_dir)

server_active = False
jlog: jlogfile.JLogFile | None = None


@app.get("/")
def servewebsite():
    return flask.render_template("interface.html")


@app.post("/logs")
def foo():
    # assert(server_active)
    json = request.get_json(force=True)
    assert isinstance(json, dict)
    text = json["text"]
    assert isinstance(text, str) or isinstance(text, False) or isinstance(text, False)
    started = json["started"]
    ended = json["ended"]
    # TODO continue the code from here on
    assert isinstance(text, str) or isinstance(text, False)
    # jlog.get_logs_by()
    pass


# TODO i am not sure if the current setup allows for the server to be spawned after it has been shut down
@app.get("/nextlog")
def nextlog():
    assert jlog is not None
    json = request.get_json()
    id = None
    ascending = False
    if isinstance(json["id"], int):
        id = (json["id"]) + 1
        ascending = True
    logs = jlog.get_logs_by(
        commit_order=jlogfile.IntRange(id, None), limit=1, ascending=ascending
    )
    assert len(logs) == 1
    return (logs[0]).json()


# if the id is none we return the logs with the samllest commit order
@app.get("/prevlog")
def prevlog():
    assert jlog is not None
    json = request.get_json()
    id: int | None = None
    ascending = True
    if isinstance(json["id"], int):
        id = (json["id"]) - 1
        ascending = False
    logs = jlog.get_logs_by(
        commit_order=jlogfile.IntRange(None, id), limit=1, ascending=ascending
    )
    assert len(logs) == 1
    return (logs[0]).json()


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
    app.run()
