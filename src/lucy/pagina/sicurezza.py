"""Protezione della pagina senza token: `Host` ammesso (contro il DNS rebinding) e, per le richieste che
cambiano qualcosa, `Origin` ammessa e corpo JSON dichiarato come tale (contro le richieste da altri siti)."""

from __future__ import annotations

import json

from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

_SICURI = {"GET", "HEAD"}


def host_ammessi(imp) -> set[str]:
    """Voci con porta esplicita (es. `192.168.1.37:8444`, dietro Caddy) restano così; le altre prendono `imp.porta`."""
    return {h if ":" in h else f"{h}:{imp.porta}"
            for h in ("127.0.0.1", "localhost", imp.host, *imp.host_ammessi)}


def controlla(request: Request) -> str | None:
    """Messaggio d'errore se la richiesta non è ammessa, altrimenti `None`."""
    imp = request.app.state.impostazioni
    ammessi = host_ammessi(imp)
    host = request.headers.get("host", "").lower()
    if host not in ammessi:
        return "indirizzo del server non ammesso"
    if request.method in _SICURI:
        return None
    origine = request.headers.get("origin")
    if origine is not None:
        schema, sep, resto = origine.partition("://")
        if schema.lower() not in ("http", "https") or not sep or resto.lower() not in ammessi:
            return "richiesta da un'altra pagina non ammessa"
    tipo = request.headers.get("content-type", "").split(";")[0].strip().lower()
    ha_corpo = (request.headers.get("content-length", "0") not in ("", "0")
                or "transfer-encoding" in request.headers)
    if ha_corpo and tipo not in ("application/json", "multipart/form-data"):
        return "il corpo della richiesta deve essere JSON"
    return None


class ProtezioneMiddleware:
    """Middleware ASGI puro (non tocca i flussi SSE): rifiuta con 403 le richieste non ammesse."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            errore = controlla(Request(scope))
            if errore is not None:
                corpo = json.dumps({"errore": errore}, ensure_ascii=False).encode("utf-8")
                await send({"type": "http.response.start", "status": 403,
                            "headers": [(b"content-type", b"application/json; charset=utf-8"),
                                        (b"content-length", str(len(corpo)).encode())]})
                await send({"type": "http.response.body", "body": corpo})
                return
        await self.app(scope, receive, send)
