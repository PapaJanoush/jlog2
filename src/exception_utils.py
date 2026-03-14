def raisedException(message, exceptiontype: Exception = Exception) -> Exception:
    try:
        raise exceptiontype(message)
    except Exception as e:
        return e


import traceback


# error to string
def e2str(e, withtraceback: bool = True) -> str:
    ret = ""
    if withtraceback:
        return traceback.format_exc(e)
    return f"{e}"


# class TraceBackException(Exception):
#    def __str__(self)
