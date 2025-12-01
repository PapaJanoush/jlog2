def print_indented(indent, msg : str):
    print(msg)

class Log: 
    def __init__(self):
        self.l = []
        self.autoprint = True
        self.__indent = 0
    def log(self, level, msg):
        if(level < 0):
            print("WARNING negative levels not implemented in the log class")
            return
        self.l.append((level, msg))
        if(self.autoprint):
            print_indented(level + self.__indent, msg)
    def printall(self):
        for log in self.l:
            print_indented(log[0], log[1]) 
    def indent(self, num):
        self.__indent += num 
        if self.__indent < 0:
            print("WARNiNG indet bellow 0 setting indent back to 0")
            self.__indent = 0


applog = Log()

def log(level, msg):
    applog.log(level,msg)    

