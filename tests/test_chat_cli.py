from pydantic_ai.models.function import FunctionModel

from lucy.chat_cli import main


def _modello():
    async def stream(messages, info):
        yield "Ciao, "
        yield "sono Lucy."

    return FunctionModel(stream_function=stream)


def test_chat_cli_esci(fascicolo, capsys):
    righe = iter(["dimmi", "/esci"])
    codice = main(["--fascicolo", str(fascicolo.radice)], leggi=lambda _: next(righe), modello=_modello())
    assert codice == 0
    assert "Ciao, sono Lucy." in capsys.readouterr().out


def test_chat_cli_fine_input(fascicolo):
    def leggi(_):
        raise EOFError

    assert main(["--fascicolo", str(fascicolo.radice)], leggi=leggi, modello=_modello()) == 0


def test_chat_cli_modello_spento(fascicolo, capsys, monkeypatch):
    monkeypatch.setenv("LUCY_MODELLO_URL", "http://127.0.0.1:9/v1")
    righe = iter(["dimmi", "/esci"])
    codice = main(["--fascicolo", str(fascicolo.radice)], leggi=lambda _: next(righe))
    out = capsys.readouterr()
    assert codice == 2
    assert "non raggiungibile" in out.err and "127.0.0.1:9" in out.err
    assert "Traceback" not in out.err + out.out
