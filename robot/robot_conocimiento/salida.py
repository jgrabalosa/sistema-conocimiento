"""Por dónde sale lo que pasa: el registro de la bóveda y los avisos de Telegram.

Con --simular no se escribe en la bóveda ni se manda nada: todo va a la pantalla.
Un fallo de Telegram nunca tumba la noche: se apunta y se sigue (fallo pasajero).
"""

from __future__ import annotations

from datetime import datetime

from . import registro
from .config import Config


class Salida:
    def __init__(self, cfg: Config, simular: bool = False, telegram=None):
        self.cfg = cfg
        self.simular = simular
        self._telegram = telegram
        self.avisos: list[str] = []

    def apuntar(self, texto: str, cuando: datetime | None = None) -> None:
        if self.simular:
            print(f"[simular] registro: {texto}")
            return
        print(texto)  # lanzado a mano se ve en pantalla; en la tarea va a logs/
        registro.apuntar(self.cfg.dir_registro, texto, cuando)

    def avisar(self, texto: str) -> None:
        self.avisos.append(texto)
        if self.simular:
            print(f"[simular] Telegram: {texto}")
            return
        try:
            if self._telegram is None:
                from .telegram import Telegram

                self._telegram = Telegram.desde_entorno()
            self._telegram.enviar(texto)
        except Exception as e:  # noqa: BLE001
            registro.apuntar(self.cfg.dir_registro,
                             f"Telegram no ha podido avisar ({type(e).__name__}: {e}). "
                             f"El aviso era: {texto}")
