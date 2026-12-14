"""Testi dell'harness: apertura, conferma, fermata, blocco e frasi degli strumenti (lucy.stato)."""

import pytest

from lucy.stato import (
    APERTURE,
    BLOCCATA,
    CONFERMA,
    FERMATA,
    apertura,
    frase_strumento,
    messaggio_fermata,
)


def test_costanti_testi_esatti():
    assert APERTURE == ("Ok, controllo.", "Lasciami verificare.", "Vediamo subito.")
    assert CONFERMA == "Ci sto ancora lavorando…"
    assert FERMATA == "Mi sono fermata."
    assert BLOCCATA == "Mi sono bloccata su questa risposta: riprova o chiedimelo in un altro modo."


def test_apertura_ruota():
    assert [apertura(n) for n in range(4)] == [
        "Ok, controllo.",
        "Lasciami verificare.",
        "Vediamo subito.",
        "Ok, controllo.",
    ]


@pytest.mark.parametrize(
    ("nome", "argomenti", "atteso"),
    [
        ("elenca_file", {}, "Guardo i file del fascicolo…"),
        ("esito", {"file": "P04.pdf"}, "Verifico P04.pdf…"),
        ("analizza", {"file": "P04.pdf"}, "Verifico P04.pdf…"),
        ("elenca_profili", {}, "Guardo i profili…"),
        ("elenca_correzioni", {}, "Guardo le correzioni disponibili…"),
        (
            "applica_correzione",
            {"correzione": "rimuovi trasparenze", "file": "P04.pdf"},
            "Applico rimuovi trasparenze a P04.pdf…",
        ),
        ("mostra_dettaglio", {"file": "P04.pdf"}, "Preparo l'immagine di P04.pdf…"),
        ("mostra_pagina", {"file": "P04.pdf"}, "Preparo l'immagine di P04.pdf…"),
        (
            "mostra_prima_dopo",
            {"originale": "P04.pdf", "corretto": "P04_x.pdf"},
            "Preparo l'immagine di P04.pdf…",
        ),
        ("strumento_sconosciuto", {}, "Ci lavoro…"),
        ("analizza", {}, "Ci lavoro…"),
        ("esito", {"file": ""}, "Ci lavoro…"),
        ("applica_correzione", {"file": "P04.pdf"}, "Ci lavoro…"),
        ("mostra_prima_dopo", {"corretto": "P04_x.pdf"}, "Ci lavoro…"),
    ],
)
def test_frase_strumento(nome, argomenti, atteso):
    assert frase_strumento(nome, argomenti) == atteso


def test_messaggio_fermata_senza_file():
    assert messaggio_fermata([]) == "Mi sono fermata."


def test_messaggio_fermata_con_file_senza_duplicati():
    assert (
        messaggio_fermata(["P01.pdf", "P04.pdf", "P01.pdf"])
        == "Mi sono fermata. Ho già controllato: P01.pdf, P04.pdf."
    )
