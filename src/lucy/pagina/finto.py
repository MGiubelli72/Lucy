"""Modello finto per le prove nel browser: risponde sempre lo stesso testo, senza rete."""

from __future__ import annotations

from pydantic_ai.models.function import FunctionModel


def modello_finto(nome_assistente: str = "Lucy") -> FunctionModel:
    testo = f"Ciao, sono {nome_assistente} (modello finto per le prove)."

    async def flusso(messaggi, info):
        # a pezzi, come un modello vero (il browser deve poter mostrare il testo che cresce)
        parole = testo.split(" ")
        for i, parola in enumerate(parole):
            yield parola + (" " if i < len(parole) - 1 else "")

    return FunctionModel(stream_function=flusso)
