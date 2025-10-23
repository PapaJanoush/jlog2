def foo():
    pass


def print_indented(indent, msg : str):
    print(msg)

class Log: 
    def __init__(self):
        self.l = []
        self.autoprint = True
    def log(self, level, msg):
        if(level < 0):
            print("WARNING negative levels not implemented in the log class")
            return
        self.l.append((level, msg))
        if(self.autoprint):
            foo()
            print_indented(level, msg)
    def printall(self):
        for log in self.l:
            print_indented(log[0], log[1])        

applog = Log()

def log(level, msg):
    applog.log(level,msg)    