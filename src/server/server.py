#TODO temporary import fix 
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

template_dir  = str(os.path.join(pathlib.Path(__file__).parent.parent, "client"))
print(template_dir)
app = flask.Flask("jlog server", template_folder=template_dir)

server_active = False
jlog : jlogfile.JLogFile = None

@app.get("/")
def servewebsite():
    return flask.render_template("interface.html")

@app.post("/logs")
def foo():
    #assert(server_active)
    json = request.get_json(force=True)
    assert(isinstance(json, dict))
    text = json["text"]
    assert(isinstance(text, str) or isinstance(text, False) or isinstance(text, False))
    started = json["started"]
    ended = json["ended"]
    #TODO continue the code from here on
    assert(isinstance(text, str) or isinstance(text, False))
    jlog.get_logs_by()
    pass

#TODO i am not sure if the current setup allows for the server to be spawned after it has been shut down

server = Process(target=app.run)
server_active = False

def start_server(host, port, jlog_ : jlogfile.JLogFile):
    global server_active
    assert(server_active)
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
    app.run()