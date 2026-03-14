import io
import os
import typing
from typing import Callable
import platform
import io
import threading

"""
sometimes when working a file you want guaratnees 
    -> we can ask a file manager if he can try to guarantee these guarantees 
        -> the file manager looks sees if he can guarantee these guarantees based on his best knowlege on what is going on in the computer 
            -> the file manager may not know everything about the file that we are trying to get certain guarantees for 
    -> the file manager then issues a guarantee and this guarantee should eventualy get closed again once a programm no longer needs the file
"""


# TODO what is a grant
# a garant is a "file" a object that als long as it is "opend" ensures that the guarantees associted with it hold true
class grant:
    ##TODO make a function definition for closing a grant
    ##grants should work with the "with ... as ...." syntax
    pass


# TODO what about making the caller decide if a grant call is blocking or non blocking

# a mapping from the absolute path of the file to  some data about the file
# TODO what about symbolic links?!?!?!? or hardlinks!?!?!?!?!


# TODO ensure that the mutex ALWAYS gets accessed when accessing the _used_files
# TODO calls that involve the mutex should always eventually terminate
_used_files_mutex = threading.Lock()
_used_files = {}

# TODO NOTE it seems like a good idea to have each grant implement methods for showing how performiing the action(s) that have been granted look like


class open_grant(grant):
    def __init__(s, abspath: str, mode: str):
        # TODO no one is supposed to touch this grant
        s.abspath = abspath  # TODO this works because strings are immutable
        s.mode = mode  # TODO this works because strings are immutable, keep mutability in mind if the constructur is supposed to support other types of inputs. callers should not be allowed to mutate the variables

    def __enter__(s):
        pass

    def __exit__(s, _, __, ___):
        with _used_files_mutex:
            _used_files.pop(s.abspath)

    def open(s):
        return io.open(s.abspath, s.mode)


# TODO important requires a lock on the _used_files
def add_grant(absfilepath, g: grant):
    _used_files[absfilepath] = g


# TODO important requires a lock on the _used_files
def remove_grant(absfilepath, g: grant):
    _used_files


def __is_abs_path(path: str):
    return os.path.abspath(path) == path


# when the grant is successful a open_grant gets returned and Exception is null
# when the grant can not be granted then None and a error gets returned
def grant_open(abspath: str, mode) -> tuple[open_grant | None, Exception | None]:
    with _used_files_mutex:
        if not __is_abs_path(abspath):
            return None, Exception("not an absolute path")
        if abspath not in _used_files:
            g = open_grant(abspath, mode)
            add_grant(abspath, g)
            return g, None
        # TODO destinguish between the type of access
        return None, Exception(
            "access to this file has already been granted to someone else"
        )
    return None, Exception(
        "could not properly access information about if the file is beeing used"
    )


# having a lock_grant means that as long as the grant is held it is guaranteed that no other process on the system can open the file(TODO does this include hardlinks and syymbolic links?), and that the filemanager will issue access to requests for this same EXACT absolute_path(#TODO here hard and symbloic links are not supported yet)


class unlock_closure:
    def __init__(self, fd, abspath):
        self.abspath: str = abspath

    def unlock(self):
        pass


class Locker:
    def lock(self, abspath: str) -> tuple[unlock_closure, Exception]:
        pass


_native_locker: Locker = None


def reserve(abspath: str) -> tuple[unlock_closure, Exception]:
    return _native_locker.lock(abspath)


system = platform.system()
if system == "Windows":
    print("Windows detected")

    def _win_ropen(path: str) -> tuple[unlock_closure, Exception]:
        # TODO
        return None, NotImplementedError()
elif system == "Darwin":
    print("macOS detected")

    def _mac_ropen(path: str) -> tuple[unlock_closure, Exception]:
        # TODO
        return None, NotImplementedError()
elif system == "Linux":
    print("Linux detected")
    import fcntl

    class linux_unlock_closure(unlock_closure):
        def __init__(s, abspath, fd):
            super(abspath)
            s.fd: io.IOBase = fd

        def unlock(s):
            err = fcntl.lockf(s.fd, fcntl.LOCK_UN)
            # TODO what should we do if unlocking fails
            if err != None:
                raise err
            s.fd.close()

    class LinuxLocker(Locker):
        def __init__(self):
            super().__init__()

        def lock(self, abspath: str) -> tuple[unlock_closure, Exception]:
            abs_path = os.path.abspath(abspath)
            # open the file for both reading and writing
            try:
                fd = open(abs_path, "r+")
                err = fcntl.lockf(fd, fcntl.LOCK_EX)
                if err == -1:
                    fd.close()
                    return (None, IOError("could not aquire the lock"))
                return (unlock_closure(fd, abs_path), None)
            except Exception as e:
                ret = (None, e)
                return ret

    _native_locker = LinuxLocker()


class lock_grant(grant):
    def __init__(s, abspath, closure):
        s.abspath = abspath
        s.closure: unlock_closure = closure

    def __enter__(s):
        pass

    def __exit__(s, _, __, ___):
        # TODO see if we should do something with the arguments
        # TODO is it actually necessary to lock the mutex, could skipping this lock result in any problems
        s.closure.unlock()
        with _used_files_mutex:
            remove_grant(s.abspath, s)


# there are two cases
# either the exception is none and you recieve a lock_grant
# or there is a exception and you dont recieve a lock grant
# so for
# lock, err = grant_lock_file(...)
# the checks
# "err is not None" and "not isinstance(lock, lock_grant) are the same
def grant_lock_file(abspath) -> tuple[lock_grant | None, Exception | None]:
    # TODO is the call to the mutex blocking or nonblocking
    with _used_files_mutex:
        if not __is_abs_path(abspath):
            return None, Exception("not an absolute path")
        if abspath in _used_files:
            # TODO destinguish between the type of access
            return None, Exception(
                "access to this file has already been granted to someone else"
            )
        # try preventing anyone from the system
        closure, err = reserve(abspath)
        if err != None:
            return None, err
        g = lock_grant(abspath, closure)
        add_grant(abspath, g)
        return g, None
    return None, Exception(
        f"could not properly retrieve information about file at {abspath}"
    )


def get_grant(grant_request) -> grant:
    pass
