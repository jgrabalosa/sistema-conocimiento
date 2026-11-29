"""La API de bots de Telegram, sin modelos: solo mandar y recibir mensajes.

Se recibe con sondeo largo (`getUpdates`), que sirve en un PC de casa sin
servidor público. El bot solo atiende al chat del lector.
"""

from __future__ import annotations

import os

import httpx

from .config import ENV_CHAT_LECTOR, ENV_TOKEN_TELEGRAM

LARGO_MAXIMO = 4096  # caracteres por mensaje


def credenciales() -> tuple[str, int]:
    token = os.environ.get(ENV_TOKEN_TELEGRAM)
    chat = os.environ.get(ENV_CHAT_LECTOR)
    if not token or not chat:
        raise RuntimeError(f"Faltan {ENV_TOKEN_TELEGRAM} o {ENV_CHAT_LECTOR} (abre una terminal "
                           "nueva si acabas de crearlas).")
    return token, int(chat)


def trocear(texto: str, largo: int = LARGO_MAXIMO) -> list[str]:
    """Parte un texto largo por líneas para que cada trozo quepa en un mensaje."""
    trozos, actual = [], ""
    for linea in texto.splitlines(keepends=True):
        while len(linea) > largo:
            if actual:
                trozos.append(actual)
                actual = ""
            trozos.append(linea[:largo])
            linea = linea[largo:]
        if len(actual) + len(linea) > largo:
            trozos.append(actual)
            actual = ""
        actual += linea
    if actual:
        trozos.append(actual)
    return trozos or [""]


class Telegram:
    def __init__(self, token: str, chat_lector: int, http: httpx.Client | None = None):
        self.base = f"https://api.telegram.org/bot{token}"
        self.chat_lector = chat_lector
        self.http = http or httpx.Client(timeout=70)

    @classmethod
    def desde_entorno(cls) -> "Telegram":
        return cls(*credenciales())

    def _llamar(self, metodo: str, **datos):
        try:
            r = self.http.post(f"{self.base}/{metodo}", json=datos)
            cuerpo = r.json()
        except (httpx.HTTPError, ValueError) as e:
            # Sin el texto original: podría llevar la URL, y la URL lleva el token.
            raise RuntimeError(f"Telegram {metodo}: {type(e).__name__}") from None
        if not cuerpo.get("ok"):
            # Nunca se enseña la URL: lleva el token.
            raise RuntimeError(f"Telegram {metodo}: {cuerpo.get('description', r.status_code)}")
        return cuerpo["result"]

    def enviar(self, texto: str, botones: list[list[tuple[str, str]]] | None = None) -> dict | None:
        """Manda un mensaje (troceado si es largo). `botones`: filas de (texto, dato). Devuelve
        el último mensaje enviado."""
        trozos = trocear(texto)
        ultimo = None
        for i, trozo in enumerate(trozos):
            datos = {"chat_id": self.chat_lector, "text": trozo}
            if botones and i == len(trozos) - 1:
                datos["reply_markup"] = {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in fila]
                                                             for fila in botones]}
            ultimo = self._llamar("sendMessage", **datos)
        return ultimo

    def contestar_boton(self, id_callback: str, texto: str = "") -> None:
        self._llamar("answerCallbackQuery", callback_query_id=id_callback, text=texto[:190])

    def quitar_botones(self, id_mensaje: int) -> None:
        try:
            self._llamar("editMessageReplyMarkup", chat_id=self.chat_lector, message_id=id_mensaje,
                         reply_markup={"inline_keyboard": []})
        except RuntimeError:
            pass  # el mensaje es viejo o ya no tenía botones

    def recibir(self, offset: int | None, espera: int = 50) -> list[dict]:
        datos = {"timeout": espera, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            datos["offset"] = offset
        return self._llamar("getUpdates", **datos)
