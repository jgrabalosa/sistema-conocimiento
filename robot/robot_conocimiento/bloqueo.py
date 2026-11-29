"""Bloqueos entre procesos (una sola escritura a la vez).

Usa el bloqueo del sistema operativo sobre un fichero abierto. Si el proceso
muere, el sistema suelta el bloqueo solo: nunca queda un bloqueo «colgado».
Los ficheros viven en la carpeta de instalación, no en la bóveda, para que
Syncthing no los copie.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

if os.name == "nt":
    import msvcrt

    def _intentar(fd: int) -> bool:
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False

    def _soltar(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _intentar(fd: int) -> bool:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def _soltar(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_UN)


class Ocupado(Exception):
    """Otro proceso tiene el bloqueo y no se ha soltado a tiempo."""


class Bloqueo:
    """`with Bloqueo(ruta, espera=10):` espera hasta `espera` segundos.

    Con espera=0 no espera: si está cogido, lanza Ocupado enseguida.
    """

    def __init__(self, ruta: Path, espera: float = 10.0, intervalo: float = 0.5):
        self.ruta = Path(ruta)
        self.espera = espera
        self.intervalo = intervalo
        self._fd: int | None = None

    def __enter__(self) -> "Bloqueo":
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.ruta, os.O_RDWR | os.O_CREAT)
        # msvcrt bloquea bytes concretos: nos aseguramos de que el byte 0 existe.
        if os.fstat(fd).st_size == 0:
            os.write(fd, b"0")
        limite = time.monotonic() + self.espera
        while True:
            os.lseek(fd, 0, os.SEEK_SET)
            if _intentar(fd):
                self._fd = fd
                return self
            if time.monotonic() >= limite:
                os.close(fd)
                raise Ocupado(str(self.ruta))
            time.sleep(self.intervalo)

    def __exit__(self, *exc) -> None:
        if self._fd is not None:
            try:
                _soltar(self._fd)
            finally:
                os.close(self._fd)
                self._fd = None
