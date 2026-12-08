import pytest

from app.dominio.arquivos import TAMANHO_MAXIMO, detectar_formato, validar_anexo
from app.dominio.ordens import RegraViolada
from app.dominio.seguranca import LimiteTentativas, hash_senha, hash_token, novo_token, verificar_senha
from app.dominio.validacoes import (cnpj_ficticio, cnpj_valido, validar_cnpj, validar_email, validar_massa,
                                    validar_padrao, validar_placa, validar_senha_nova)

PDF = b"%PDF-1.4 conteudo"
JPG = b"\xff\xd8\xff\xe0" + b"0" * 20
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def test_cnpj():
    assert cnpj_valido("11.222.333/0001-81")
    assert not cnpj_valido("11.222.333/0001-82")
    assert not cnpj_valido("11.111.111/1111-11")
    assert validar_cnpj("11222333000181") == "11.222.333/0001-81"
    with pytest.raises(RegraViolada):
        validar_cnpj("123")
    for i in range(1, 30):
        assert cnpj_valido(cnpj_ficticio(i))


def test_placa_antiga_e_mercosul():
    assert validar_placa("ftx-2b31") == "FTX-2B31"
    assert validar_placa("ABC1234") == "ABC1234"
    assert validar_placa("BRA2E19") == "BRA2E19"
    with pytest.raises(RegraViolada, match="Mercosul"):
        validar_placa("AB12345")


def test_ctr_mtr_cdf_explicam_o_formato():
    assert validar_padrao("ctr", " 2026/000451 ") == "2026/000451"
    assert validar_padrao("ctr", "001245890") == "001245890"   # só números, como no Coletas Online
    with pytest.raises(RegraViolada, match="por exemplo 001245890"):
        validar_padrao("ctr", "abc")
    assert validar_padrao("mtr", "2611000123") == "2611000123"
    assert validar_padrao("mtr", "p2538") == "P2538"  # MTR provisório do manual da CETESB
    with pytest.raises(RegraViolada):
        validar_padrao("mtr", "12-34")


def test_email_senha_peso():
    assert validar_email(" Ana@Exemplo.com ") == "ana@exemplo.com"
    with pytest.raises(RegraViolada):
        validar_email("ana@")
    validar_senha_nova("caçamba123")
    with pytest.raises(RegraViolada):
        validar_senha_nova("12345678")
    validar_massa(5200)
    with pytest.raises(RegraViolada):
        validar_massa(52000000)


def test_senha_guardada_com_hash():
    h = hash_senha("rcc12345")
    assert "rcc12345" not in h and h.startswith("pbkdf2_sha256$")
    assert verificar_senha("rcc12345", h)
    assert not verificar_senha("errada", h)
    assert not verificar_senha("rcc12345", "lixo")
    assert hash_senha("rcc12345") != h  # sal diferente a cada vez


def test_token_e_limite_de_tentativas():
    t = novo_token()
    assert len(t) > 30 and hash_token(t) != t
    lim = LimiteTentativas(maximo=3, janela_s=60)
    for _ in range(3):
        assert not lim.bloqueado("a@b.com", agora=100)
        lim.falhou("a@b.com", agora=100)
    assert lim.bloqueado("a@b.com", agora=120)
    assert not lim.bloqueado("a@b.com", agora=200)  # passou a janela


def test_arquivos_pelo_conteudo():
    assert detectar_formato(PDF[:8]) == "pdf"
    assert detectar_formato(JPG[:8]) == "jpeg"
    assert detectar_formato(PNG[:8]) == "png"
    assert detectar_formato(b"MZ\x90\x00") is None
    assert validar_anexo("ctr", "transportadora", PDF)[0] == "pdf"
    assert validar_anexo("foto_instalacao", "transportadora", JPG)[0] == "jpeg"
    with pytest.raises(RegraViolada, match="Formato"):
        validar_anexo("foto_instalacao", "transportadora", PDF)
    with pytest.raises(RegraViolada, match="Formato"):
        validar_anexo("ctr", "transportadora", b"MZ falso.pdf")
    with pytest.raises(RegraViolada, match="Só a destinador"):
        validar_anexo("cdf", "construtora", PDF)
    with pytest.raises(RegraViolada, match="10 MB"):
        validar_anexo("cdf", "destinador", b"%PDF-" + b"0" * TAMANHO_MAXIMO)
