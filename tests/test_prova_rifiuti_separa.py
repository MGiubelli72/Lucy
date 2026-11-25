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
