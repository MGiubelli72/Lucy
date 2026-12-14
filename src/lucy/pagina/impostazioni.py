"""Impostazioni della pagina operatore: cartelle, rete, limite di caricamento, utenti e nomi mostrati."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Operatore:
    id: str
    nome: str
    sigla: str

    def to_dict(self) -> dict:
        return asdict(self)


def _percorso_utenti() -> Path:
    from lucy.pagina.utenti import percorso_utenti  # import qui: utenti.py importa questo modulo

    return percorso_utenti()


@dataclass
class Impostazioni:
    dati: Path
    ricette: Path
    host: str = "127.0.0.1"
    porta: int = 8100
    limite_mb: int = 500
    limite_totale_mb: int = 2000
    conferma_secondi: int = 30  # ogni quanto Lucy dice «ci sto ancora lavorando»
    passo_massimo_secondi: int = 180  # silenzio massimo del modello prima di dichiararlo bloccato
    file_massimo_secondi: int = 600  # tempo massimo per un file (lo usa l'analisi)
    utenti: Path = field(default_factory=_percorso_utenti)  # file degli utenti (lucy-utenti)
    sessione_secondi: int = 43200  # 12 ore fisse dall'accesso, senza uscita per inattività
    nome_soluzione: str = "Graphic AI"
    nome_assistente: str = "Lucy"
    host_ammessi: list[str] = field(default_factory=list)

    @classmethod
    def da_ambiente(cls) -> Impostazioni:
        from lucy.pagina.utenti import percorso_utenti
        from lucy.strumenti import RICETTE_PREDEFINITE

        kw: dict = {
            "dati": Path(os.environ.get("LUCY_DATI") or "dati-pagina"),
            "ricette": Path(os.environ.get("LUCY_RICETTE") or RICETTE_PREDEFINITE),
            "utenti": percorso_utenti(),
        }
        if v := os.environ.get("LUCY_PORTA"):
            kw["porta"] = _intero("LUCY_PORTA", v)
        if v := os.environ.get("LUCY_LIMITE_MB"):
            kw["limite_mb"] = _intero("LUCY_LIMITE_MB", v)
        if v := os.environ.get("LUCY_LIMITE_TOTALE_MB"):
            kw["limite_totale_mb"] = _intero("LUCY_LIMITE_TOTALE_MB", v)
        for chiave, env in (("conferma_secondi", "LUCY_CONFERMA_SECONDI"),
                            ("passo_massimo_secondi", "LUCY_PASSO_MASSIMO_SECONDI"),
                            ("file_massimo_secondi", "LUCY_FILE_MASSIMO_SECONDI")):
            if v := os.environ.get(env):
                kw[chiave] = _intero(env, v)
        if v := os.environ.get("LUCY_HOST_AMMESSI"):
            kw["host_ammessi"] = [h.strip() for h in v.split(",") if h.strip()]
        return cls(**kw)


def _intero(nome: str, valore: str) -> int:
    try:
        n = int(valore)
    except ValueError:
        raise ValueError(f"{nome} deve essere un numero intero, non {valore!r}") from None
    if n <= 0:
        raise ValueError(f"{nome} deve essere maggiore di zero")
    return n

