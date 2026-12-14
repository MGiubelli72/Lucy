"""Utenti della pagina di Lucy: password con scrypt, file JSON e comando `lucy-utenti`.

Le password non vengono mai scritte in chiaro (né nel file, né nei log, né negli argomenti del comando).
Il file è riletto quando cambia il suo `mtime_ns`, così i cambi fatti dal comando valgono subito nel server.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from lucy.pagina.impostazioni import Operatore

NOME_VALIDO = re.compile(r"[a-z0-9._-]{1,32}")
RUOLI = ("operatore", "amministratore")
LUNGHEZZA_MINIMA_PASSWORD = 8

_N, _R, _P, _DKLEN = 16384, 8, 1, 32
_MAXMEM = 64 * 1024 * 1024


def _scrypt(password: str, sale: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=sale, n=n, r=r, p=p, dklen=_DKLEN, maxmem=_MAXMEM)


def hash_password(password: str) -> str:
    sale = secrets.token_bytes(16)
    derivata = _scrypt(password, sale, _N, _R, _P)
    return "scrypt${}${}${}${}${}".format(
        _N, _R, _P, base64.b64encode(sale).decode("ascii"), base64.b64encode(derivata).decode("ascii")
    )


def verifica_password(password: str, codificato: str) -> bool:
    try:
        schema, n, r, p, sale_b64, hash_b64 = codificato.split("$")
        if schema != "scrypt":
            return False
        atteso = base64.b64decode(hash_b64, validate=True)
        derivata = _scrypt(password, base64.b64decode(sale_b64, validate=True), int(n), int(r), int(p))
    except (ValueError, TypeError, MemoryError):
        return False
    return hmac.compare_digest(derivata, atteso)


def normalizza_nome(nome: str) -> str:
    return nome.strip().lower()


# Hash di una password inventata: serve a spendere lo stesso tempo anche quando il nome non esiste.
_HASH_FINTO = hash_password(secrets.token_urlsafe(16))


@dataclass(frozen=True)
class Utente:
    id: str
    nome: str
    sigla: str
    ruolo: str  # "operatore" oppure "amministratore"
    attivo: bool
    password: str  # hash scrypt, mai la password in chiaro
    password_cambiata: float  # timestamp Unix

    def operatore(self) -> Operatore:
        return Operatore(self.id, self.nome, self.sigla)

    def to_dict_pubblico(self) -> dict:
        return {"id": self.id, "nome": self.nome, "sigla": self.sigla, "ruolo": self.ruolo}


class Utenti:
    def __init__(self, percorso: Path):
        self.percorso = Path(percorso)
        self._mtime: int | None = None
        self._utenti: list[Utente] = []

    # --- lettura ---
    def _carica(self) -> list[Utente]:
        try:
            mtime = self.percorso.stat().st_mtime_ns
        except FileNotFoundError:
            self._mtime, self._utenti = None, []
            return self._utenti
        if mtime != self._mtime:
            dati = json.loads(self.percorso.read_text(encoding="utf-8"))
            self._utenti = [Utente(**u) for u in dati.get("utenti", [])]
            self._mtime = mtime
        return self._utenti

    def elenco(self) -> list[Utente]:
        return list(self._carica())

    def utente(self, id: str) -> Utente | None:
        return next((u for u in self._carica() if u.id == id), None)

    def attivi(self) -> list[Utente]:
        return [u for u in self._carica() if u.attivo]

    def accedi(self, nome: str, password: str) -> Utente | None:
        utente = self.utente(normalizza_nome(nome))
        if utente is None:
            verifica_password(password, _HASH_FINTO)
            return None
        if not verifica_password(password, utente.password):
            return None
        return utente if utente.attivo else None

    # --- scrittura ---
    def _salva(self, utenti: list[Utente]) -> None:
        self.percorso.parent.mkdir(parents=True, exist_ok=True)
        fd, temporaneo = tempfile.mkstemp(dir=self.percorso.parent, prefix=self.percorso.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"utenti": [asdict(u) for u in utenti]}, f, ensure_ascii=False, indent=2)
            os.chmod(temporaneo, 0o600)
            os.replace(temporaneo, self.percorso)
        except BaseException:
            try:
                os.unlink(temporaneo)
            except FileNotFoundError:
                pass
            raise
        self._utenti = utenti
        self._mtime = self.percorso.stat().st_mtime_ns

    def _modifica(self, id: str, **campi) -> None:
        utenti = list(self._carica())
        for i, u in enumerate(utenti):
            if u.id == id:
                utenti[i] = replace(u, **campi)
                self._salva(utenti)
                return
        raise KeyError(id)

    def aggiungi(self, id: str, nome: str, sigla: str, ruolo: str, password: str) -> Utente:
        if not NOME_VALIDO.fullmatch(id):
            raise ValueError(f"id non valido: {id!r} (ammessi lettere minuscole, cifre, '.', '_', '-', al massimo 32)")
        if ruolo not in RUOLI:
            raise ValueError(f"ruolo non valido: {ruolo!r}")
        if self.utente(id) is not None:
            raise ValueError(f"l'utente {id!r} esiste già")
        nuovo = Utente(id, nome, sigla, ruolo, True, hash_password(password), time.time())
        self._salva([*self._carica(), nuovo])
        return nuovo

    def cambia_password(self, id: str, password: str) -> None:
        self._modifica(id, password=hash_password(password), password_cambiata=time.time())

    def imposta_attivo(self, id: str, attivo: bool) -> None:
        if attivo:
            self._modifica(id, attivo=True)
        else:  # disattivare chiude le sessioni aperte: dopo `riattiva` i vecchi cookie restano invalidi
            self._modifica(id, attivo=False, password_cambiata=time.time())


def percorso_utenti() -> Path:
    if os.environ.get("LUCY_UTENTI"):
        return Path(os.environ["LUCY_UTENTI"])
    return Path(os.environ.get("LUCY_DATI") or "dati-pagina") / "utenti.json"


# --- comando lucy-utenti ---
class _Errore(Exception):
    pass


def _leggi_password(da_stdin: bool) -> str:
    if da_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        password = getpass.getpass("Password: ")
        if getpass.getpass("Ripeti la password: ") != password:
            raise _Errore("le due password non coincidono")
    if len(password) < LUNGHEZZA_MINIMA_PASSWORD:
        raise _Errore(f"la password deve avere almeno {LUNGHEZZA_MINIMA_PASSWORD} caratteri")
    return password


def _costruisci_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lucy-utenti", description="Gestione degli utenti di Lucy.")
    parser.add_argument("--file", type=Path, help="file degli utenti (predefinito: LUCY_UTENTI o dati-pagina/utenti.json)")
    sotto = parser.add_subparsers(dest="comando", required=True)

    aggiungi = sotto.add_parser("aggiungi", help="aggiunge un utente")
    aggiungi.add_argument("id")
    aggiungi.add_argument("--nome", required=True)
    aggiungi.add_argument("--sigla", required=True)
    aggiungi.add_argument("--amministratore", action="store_true")
    password = sotto.add_parser("password", help="cambia la password di un utente")
    password.add_argument("id")
    for nome in (aggiungi, password):
        nome.add_argument("--password-stdin", action="store_true",
                          help="legge la password da una riga di stdin (solo per Playwright e i test)")
    sotto.add_parser("disattiva", help="disattiva un utente").add_argument("id")
    sotto.add_parser("riattiva", help="riattiva un utente").add_argument("id")
    sotto.add_parser("elenco", help="elenca gli utenti")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _costruisci_parser().parse_args(argv)
    utenti = Utenti(args.file or percorso_utenti())
    try:
        if args.comando == "aggiungi":
            ruolo = "amministratore" if args.amministratore else "operatore"
            # Controlli prima di chiedere la password, per non farla digitare inutilmente.
            if not NOME_VALIDO.fullmatch(args.id):
                raise _Errore(f"id non valido: {args.id!r} (ammessi lettere minuscole, cifre, '.', '_', '-', al massimo 32)")
            if utenti.utente(args.id) is not None:
                raise _Errore(f"l'utente {args.id!r} esiste già")
            utenti.aggiungi(args.id, args.nome, args.sigla, ruolo, _leggi_password(args.password_stdin))
            print(f"Utente {args.id} aggiunto ({ruolo}).")
        elif args.comando == "elenco":
            for u in utenti.elenco():
                print(f"{u.id}\t{u.nome}\t{u.sigla}\t{u.ruolo}\t{'attivo' if u.attivo else 'disattivato'}")
        else:
            if utenti.utente(args.id) is None:
                raise _Errore(f"utente inesistente: {args.id!r}")
            if args.comando == "password":
                utenti.cambia_password(args.id, _leggi_password(args.password_stdin))
                print(f"Password di {args.id} cambiata.")
            else:
                utenti.imposta_attivo(args.id, args.comando == "riattiva")
                print(f"Utente {args.id} {'riattivato' if args.comando == 'riattiva' else 'disattivato'}.")
    except (_Errore, ValueError) as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
