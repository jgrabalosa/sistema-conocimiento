import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from robot_conocimiento import config  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    """Una configuración igual que la real, pero con la bóveda y la instalación en tmp."""
    texto = (RAIZ / "config.toml").read_text(encoding="utf-8")
    boveda = tmp_path / "boveda"
    inst = tmp_path / "inst"
    boveda.mkdir()
    texto = texto.replace('boveda = "C:/Users/TU_USUARIO/Documents/Conocimiento"', f'boveda = "{boveda.as_posix()}"')
    texto = texto.replace('instalacion = ""', f'instalacion = "{inst.as_posix()}"')
    texto = texto.replace('zotero = "C:/Users/TU_USUARIO/Zotero"', f'zotero = "{(tmp_path / "zotero").as_posix()}"')
    # En los tests, los trabajos empiezan apagados: cada test enciende los suyos.
    for t in ("capitulos", "estudio", "repaso", "mantenimiento"):
        texto = texto.replace(f"\n{t} = true", f"\n{t} = false")
    ruta = tmp_path / "config.toml"
    ruta.write_text(texto, encoding="utf-8")
    monkeypatch.setenv("ROBOT_CONOCIMIENTO_CONFIG", str(ruta))
    return config.cargar()


class Enviado(str):
    botones = None


class TelegramFalso:
    def __init__(self, chat_lector=111):
        self.chat_lector = chat_lector
        self.enviados = []
        self.pendientes = []
        self.quitados = []

    def enviar(self, texto, botones=None):
        m = Enviado(texto)
        m.botones = botones
        self.enviados.append(m)
        return {"message_id": len(self.enviados)}

    def contestar_boton(self, id_callback, texto=""):
        pass

    def quitar_botones(self, id_mensaje):
        self.quitados.append(id_mensaje)

    def recibir(self, offset, espera=50):
        r, self.pendientes = self.pendientes, []
        return r


@pytest.fixture
def tg():
    return TelegramFalso()
