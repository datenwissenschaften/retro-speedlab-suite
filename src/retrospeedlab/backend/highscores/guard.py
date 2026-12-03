import os
import resource
import runpy
import sys
from importlib import import_module
from pathlib import Path

REFUSED_EVENTS = frozenset(
    {
        "socket.__new__",
        "socket.bind",
        "socket.connect",
        "socket.getaddrinfo",
        "socket.sendto",
        "subprocess.Popen",
        "os.system",
        "os.exec",
        "os.fork",
        "os.forkpty",
        "os.posix_spawn",
        "os.spawn",
        "os.kill",
        "os.killpg",
        "ctypes.dlopen",
        "ctypes.dlsym",
        "ctypes.call_function",
    }
)
CHANGING_EVENTS = frozenset(
    {"os.chmod", "os.chown", "os.link", "os.mkdir", "os.remove", "os.rename", "os.rmdir", "os.symlink", "os.truncate"}
)
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
WRITE_MODES = frozenset("wax+")
TRUSTED_MODULES = ("ctypes", "pyxel")
PROCESSES = Path("/proc")
CPU_SECONDS = 60
ADDRESS_SPACE_BYTES = 2 * 1024 * 1024 * 1024
FILE_BYTES = 1024 * 1024


def inside(roots: tuple[Path, ...], path: object) -> bool:
    if isinstance(path, int):
        return True
    if not isinstance(path, str | bytes | os.PathLike):
        return False
    resolved = Path(os.fsdecode(path)).resolve()
    return not resolved.is_relative_to(PROCESSES) and any(resolved.is_relative_to(root) for root in roots)


def readable(root: Path, app: Path) -> tuple[Path, ...]:
    prefixes = {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix}
    return (root, app, *(Path(prefix).resolve() for prefix in sorted(prefixes)))


def writes(mode: object, flags: object) -> bool:
    by_mode = isinstance(mode, str) and not WRITE_MODES.isdisjoint(mode)
    return by_mode or (isinstance(flags, int) and flags & WRITE_FLAGS != 0)


def guard(root: Path, app: Path) -> None:
    writable, reachable = (root,), readable(root, app)

    def refuse(event: str, arguments: tuple[object, ...]) -> None:
        if event in REFUSED_EVENTS:
            raise PermissionError(f"The replay may not {event}")
        if event == "open" and writes(arguments[1], arguments[2]) and not inside(writable, arguments[0]):
            raise PermissionError(f"The replay may not write {arguments[0]!r}")
        if event == "open" and not inside(reachable, arguments[0]):
            raise PermissionError(f"The replay may not read {arguments[0]!r}")
        if event in CHANGING_EVENTS and not inside(writable, arguments[0]):
            raise PermissionError(f"The replay may not change {arguments[0]!r}")

    sys.addaudithook(refuse)


# set here, not in a preexec_fn, which is unsafe in the backend's threaded process
def limited() -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_SPACE_BYTES, ADDRESS_SPACE_BYTES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_BYTES, FILE_BYTES))
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def main(root: Path, app: Path, verifier: str, cartridge: str) -> None:
    limited()
    for module in TRUSTED_MODULES:
        import_module(module)
    guard(root.resolve(), app.resolve())
    sys.path.insert(0, str(app))
    sys.argv = [verifier, cartridge]
    runpy.run_module(verifier, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
