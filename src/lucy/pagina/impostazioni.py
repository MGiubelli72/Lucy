"""Impostazioni della pagina operatore: cartelle, rete, limite di caricamento, operatori e nomi mostrati."""

from __future__ import annotations

import json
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


def _operatori_predefiniti() -> list[Operatore]:
    return [Operatore("op1", "Operatore 1", "O1"), Operatore("op2", "Operatore 2", "O2")]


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
    operatori: list[Operatore] = field(default_factory=_operatori_predefiniti)
    nome_soluzione: str = "Graphic AI"
    nome_assistente: str = "Lucy"
    host_ammessi: list[str] = field(default_factory=list)

    def operatore(self, operatore_id: str | None) -> Operatore | None:
        return next((o for o in self.operatori if o.id == operatore_id), None)

    @classmethod
    def da_ambiente(cls) -> Impostazioni:
        from lucy.strumenti import RICETTE_PREDEFINITE

        kw: dict = {
            "dati": Path(os.environ.get("LUCY_DATI") or "dati-pagina"),
            "ricette": Path(os.environ.get("LUCY_RICETTE") or RICETTE_PREDEFINITE),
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
        if v := os.environ.get("LUCY_OPERATORI"):
            kw["operatori"] = _leggi_operatori(Path(v))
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


def _leggi_operatori(percorso: Path) -> list[Operatore]:
    try:
        voci = json.loads(percorso.read_text(encoding="utf-8"))
        operatori = [Operatore(str(v["id"]), str(v["nome"]), str(v["sigla"])) for v in voci]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError(f"LUCY_OPERATORI: file degli operatori non leggibile ({percorso}): {e}") from e
    ids = [o.id for o in operatori]
    if not operatori or any(not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("LUCY_OPERATORI: serve almeno un operatore, con id non vuoti e tutti diversi")
    return operatori
