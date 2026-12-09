from lucy.pagina.file_prova import genera


def test_genera_i_tre_file(tmp_path):
    percorsi = genera(tmp_path / "x")
    assert [p.name for p in percorsi] == ["buono.pdf", "senza_abbondanza.pdf", "rotto.pdf"]
    assert (tmp_path / "x" / "rotto.pdf").read_bytes() == b"%PDF-1.7 rotto"
    assert (tmp_path / "x" / "buono.pdf").read_bytes().startswith(b"%PDF")
