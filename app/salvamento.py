import json, os
from pathlib import Path
from .core import CONFIG, novo_macro

ARQUIVO = Path(os.getenv("APPDATA", str(Path.home()))) / "PoEMacros" / "dados.json"

def normalizar(d):
    """Completa campos ausentes e rejeita tipos errados."""
    def mesclar(base, extra):
        for k, v in extra.items():
            if k in base:
                ok = isinstance(v, (int, float)) if type(base[k]) in (int, float) else isinstance(v, type(base[k]))
                if not ok:
                    raise ValueError(f"Campo inválido: {k}")
                base[k] = type(base[k])(v)
        return base
    def arrumar_estoque(lista):
        from .relics_ui import arrumar
        return arrumar({"relics": lista})["relics"]
    def lembrete(x):
        from .lembretes_ui import novo_lembrete
        return mesclar(novo_lembrete(), x)
    def setup(x):
        from .relics_ui import arrumar, novo_setup
        s = mesclar(novo_setup(), x)
        for r in s["relics"]:
            if not {"base", "l", "c", "unica", "mods"} <= r.keys():
                raise ValueError("Relic inválida")
        return arrumar(s)
    def relic(x):
        if not {"id", "nome", "base", "unica", "mods"} <= x.keys():
            raise ValueError("Relic inválida")
        return x
    def texto(x):
        if not all(isinstance(x.get(k), str) for k in ("id", "nome", "texto")):
            raise ValueError("Texto inválido")
        return x
    def mouse(x):
        from .mouse import BOTOES, novo_mouse
        m = mesclar(novo_mouse(), x)
        if m["botao"] not in BOTOES:
            raise ValueError("Botão de mouse inválido")
        return m
    return {"mouse": [mouse(x) for x in d.get("mouse", [])],
            "textos": [texto(x) for x in d.get("textos", [])],
            "estoque": arrumar_estoque([relic(x) for x in d.get("estoque", [])]),
            "lembretes": [lembrete(x) for x in d.get("lembretes", [])],
            "setups": [setup(x) for x in d.get("setups", [])],
            "config": mesclar(dict(CONFIG), d.get("config", {})),
            "macros": [mesclar(novo_macro(m.get("tipo")), m) for m in d["macros"]]}

def salvar(dados, arq=ARQUIVO):
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, arq)

def carregar(arq=ARQUIVO):
    """Retorna (dados, aviso)."""
    padrao = {"mouse": [], "textos": [], "estoque": [], "lembretes": [], "setups": [], "config": dict(CONFIG), "macros": [novo_macro()]}
    if not arq.exists():
        return padrao, ""
    try:
        return normalizar(json.loads(arq.read_text(encoding="utf-8"))), ""
    except Exception as e:
        copia = arq.with_suffix(".corrompido")
        os.replace(arq, copia)
        return padrao, f"Configuração corrompida ({e}). Cópia guardada em {copia}."
