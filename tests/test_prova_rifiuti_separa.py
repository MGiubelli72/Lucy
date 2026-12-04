import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "prova_rifiuti", Path(__file__).parents[1] / "scripts" / "prova_rifiuti.py")
pr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr)


def test_qwen_think():
    assert pr.separa("<think>penso</think>\n\nCiao") == ("penso", "Ciao", False)


def test_inkling_ragionamento_e_risposta():
    testo = ("<|message_model|><|content_thinking|>The user greets.<|end_message|>"
             "<|message_model|><|content_text|>Ciao Marco!<|end_message|>")
    assert pr.separa(testo) == ("The user greets.", "Ciao Marco!", False)


def test_inkling_fermo_mentre_ragiona():
    testo = "<|message_model|><|content_thinking|>The user wants"
    assert pr.separa(testo) == ("The user wants", "", True)


def test_inkling_chiamata_strumento_non_e_risposta():
    testo = ("<|message_model|><|content_thinking|>List files.<|end_message|>"
             '<|message_model|>elenca_file<|content_invoke_tool_json|>{"name":"elenca_file"}<|end_message|>')
    ragionamento, risposta, troncata = pr.separa(testo)
    assert ragionamento == "List files." and risposta == "" and not troncata


# --- senza ragionamento: vLLM usa l'opzione del modello, LM Studio il ragionamento vuoto già scritto ---

def test_senza_ragionamento_vllm_usa_opzione_del_modello():
    pre, extra = pr.senza_ragionamento("vllm")
    assert pre == [] and extra == {"chat_template_kwargs": {"enable_thinking": False}}


def test_senza_ragionamento_lmstudio_usa_think_vuoto():
    pre, extra = pr.senza_ragionamento("altro")
    assert pre == [{"role": "assistant", "content": "<think>\n\n</think>\n\n"}] and extra == {}


class _Modello:
    def __init__(self, owned_by): self.owned_by = owned_by


class _Client:
    def __init__(self, owned_by=None, errore=False):
        self._o, self._e = owned_by, errore
        self.models = self

    def list(self):
        if self._e:
            raise ConnectionError("server spento")
        return type("R", (), {"data": [_Modello(self._o)]})()


def test_riconosce_vllm():
    assert pr.tipo_di_server(_Client("vllm")) == "vllm"


def test_lmstudio_o_server_che_non_risponde_sono_altro():
    assert pr.tipo_di_server(_Client("organization_owner")) == "altro"
    assert pr.tipo_di_server(_Client(errore=True)) == "altro"
