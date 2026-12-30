from app import core, salvamento

def test_variaveis():
    assert core.substituir("/trade {canal} #{contador}", "br", 3) == "/trade br #3"

def test_sequencia():
    m = {**core.novo_macro(), "canais": "1\n#2\n3", "mensagem": "ola", "ciclos": 2}
    r = list(core.envios(m))
    assert [x[0] for x in r] == ["1", "3", "1", "3"]
    assert ("texto", "/trade 1") in r[0][2] and r[0][1] == "$ ola"

def test_salvar_carregar(tmp_path):
    arq = tmp_path / "d.json"
    d = {"mouse": [], "textos": [], "estoque": [], "lembretes": [], "setups": [], "config": dict(core.CONFIG), "macros": [core.novo_macro()]}
    salvamento.salvar(d, arq)
    assert salvamento.carregar(arq)[0] == d
    arq.write_text("{quebrado")
    assert salvamento.carregar(arq)[1]

def test_prefixo_sufixo():
    from app.dados_poe2 import MODS, PREFIXOS
    assert len(PREFIXOS) == 18 and len(MODS) - len(PREFIXOS) == 17

def test_repeticao_por_canal():
    m = {**core.novo_macro(), "canais": "1\n3*3", "mensagem": "x", "ciclos": 1}
    r = list(core.envios(m))
    assert sum(v == "/trade 3" for k, v in r[1][2]) == 3 and sum(v == "/trade 1" for k, v in r[0][2]) == 1
