import asyncio
import fcntl
import os
import pty
import signal
import struct
import subprocess
import termios
from pathlib import Path
from typing import AsyncIterator

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

# Dossier racine du terminal : chemin relatif défini dans .env
ROOT_DIR = (BASE_DIR / os.getenv("terminalSandboxPath", "./workspace")).resolve()
ROOT_DIR.mkdir(parents=True, exist_ok=True)

SHELL = os.getenv("SHELL", "/bin/bash")


def _set_winsize(fd: int, rows: int, cols: int) -> None:
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def _make_controlling_tty() -> None:
    # Exécuté dans le processus fils : le pty devient son terminal de contrôle
    # (nécessaire pour nano, mysql, Ctrl+C, etc.)
    fcntl.ioctl(0, termios.TIOCSCTTY, 1)


class TerminalSession:
    """Un shell interactif dans un pseudo-terminal, lancé depuis ROOT_DIR."""

    def __init__(self, root_dir: Path = ROOT_DIR, shell: str = SHELL):
        self._root_dir = root_dir
        self._shell = shell
        self._master: int | None = None
        self._proc: subprocess.Popen | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._queue: asyncio.Queue[bytes | None] = asyncio.Queue()

    def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        master, slave = pty.openpty()
        _set_winsize(master, 24, 80)

        env = {**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor"}
        self._proc = subprocess.Popen(
            [self._shell, "-i"],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=self._root_dir,
            env=env,
            start_new_session=True,
            preexec_fn=_make_controlling_tty,
            close_fds=True,
        )
        os.close(slave)
        self._master = master
        self._loop.add_reader(master, self._on_readable)

    def _on_readable(self) -> None:
        try:
            data = os.read(self._master, 65536)
        except OSError:
            data = b""
        if data:
            self._queue.put_nowait(data)
        else:
            self._loop.remove_reader(self._master)
            self._queue.put_nowait(None)  # le shell s'est terminé

    async def output(self) -> AsyncIterator[bytes]:
        """Flux de la sortie du shell ; se termine quand le shell se ferme."""
        while (data := await self._queue.get()) is not None:
            yield data

    def write(self, data: str) -> None:
        os.write(self._master, data.encode())

    def resize(self, rows: int, cols: int) -> None:
        _set_winsize(self._master, rows, cols)
        os.killpg(self._proc.pid, signal.SIGWINCH)

    def close(self) -> None:
        if self._master is None:
            return
        self._loop.remove_reader(self._master)
        try:
            os.killpg(self._proc.pid, signal.SIGHUP)
        except ProcessLookupError:
            pass
        self._proc.wait()
        os.close(self._master)
        self._master = None

if __name__ == "__main__":
    pass