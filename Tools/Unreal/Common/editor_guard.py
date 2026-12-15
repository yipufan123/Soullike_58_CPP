# template-sync: shared
"""Cooperative project mutex for editor mutations. The kernel releases it on process exit."""
import builtins
from contextlib import contextmanager
import json
import os
from pathlib import Path
from uuid import uuid4

from . import retries, session


class Busy(RuntimeError):
    pass


def _folder():
    from . import runtime
    if runtime.root() != Path(__file__).resolve().parents[3]:
        raise RuntimeError("Wrong editor project. Check module paths.")
    return runtime.output()


def _lock(file):
    file.seek(0)
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)


class Lease:
    """Never replace or remove the lock file. Its first byte is locked, the rest is informational."""
    def __init__(self, folder, operation, owner):
        if not all(isinstance(v, str) and v.strip() for v in (operation, owner)):
            raise ValueError("Supply a nonempty operation and owner")
        self.permit = uuid4().hex
        self._file = (Path(folder) / "editor.lock").open("a+b", buffering=0)
        try:
            try:
                _lock(self._file)
            except OSError as exc:
                self._file.seek(1)
                label = self._file.read(1024).decode("utf8", "replace")
                raise Busy("Editor reserved or lock unavailable: " + label) from exc
            self._file.truncate(1)
            self._file.write(json.dumps(dict(pid=os.getpid(), operation=operation[:128],
                                             owner=owner[:128]), ensure_ascii=False).encode())
        except BaseException:
            self.release()
            raise

    def authorize(self, permit):
        if self._file.closed or not permit or self.permit != permit:
            raise PermissionError("Only the holder may cancel this operation")

    def release(self):
        try:
            if not self._file.closed and getattr(self, "_editor", False):
                session.invalidate()
        finally:
            self._file.close()


def _acquire(operation, owner):
    import vibeue
    from . import runtime
    from .scenario import KEY
    lease = Lease(_folder(), operation, owner)
    try:
        if (hasattr(builtins, KEY) or runtime.world(True) or
                vibeue.exec_tool("EditorToolset.EditorAppToolset", "IsPIERunning")):
            raise Busy("PIE or another automation job is active")
        lease._editor = True
        session.invalidate()
        return lease
    except BaseException:
        lease.release()
        raise


@contextmanager
def edit(operation, owner):
    """Run a synchronous edit, map switch or setting change inside one editor call."""
    lease = _acquire(operation, owner)
    try:
        with session.phase("editor"):
            yield
    finally:
        lease.release()


def start_pie(suite):
    """Transfer the lease to the async driver. Never expire a slow job by wall time."""
    lease = _acquire("PIE", suite.name)
    try:
        lease.history = retries.History(_folder())
        lease.scope = retries.suite_scope(suite)
        lease.history.check(lease.scope)
        return lease
    except BaseException:
        lease.release()
        raise
