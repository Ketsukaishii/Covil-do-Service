"""Procura a versão mais nova no GitHub Releases e instala por cima."""
import hashlib, json, os, subprocess, tempfile, urllib.request
from .versao import REPO, VERSAO

CABECALHO = {"User-Agent": "CovilDoService-atualizador"}

def _num(v):
    return tuple(int(x) for x in v.lstrip("v").split("."))

def verificar():
    """Retorna (versao, url, sha256, erro). versao None = já está atualizado ou deu erro."""
    if not REPO:
        return None, None, "", "Endereço do GitHub não configurado."
    try:
        pedido = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest", headers=CABECALHO)
        with urllib.request.urlopen(pedido, timeout=15) as r:
            dados = json.load(r)
        versao = dados["tag_name"].lstrip("v")
        if _num(versao) <= _num(VERSAO):
            return None, None, "", ""
        asset = next(a for a in dados["assets"] if a["name"].endswith("-Setup.exe"))
        return versao, asset["browser_download_url"], (asset.get("digest") or "").removeprefix("sha256:"), ""
    except Exception as e:
        return None, None, "", f"Não consegui verificar: {e}"

def baixar_e_instalar(url, sha256=""):
    """Baixa o instalador e o executa em modo silencioso. O app deve fechar logo depois."""
    if not url.startswith("https://github.com/"):
        raise ValueError("Endereço de download não confiável.")
    destino = os.path.join(tempfile.mkdtemp(), "CovilDoService-Setup.exe")
    pedido = urllib.request.Request(url, headers=CABECALHO)
    with urllib.request.urlopen(pedido, timeout=60) as r, open(destino, "wb") as f:
        f.write(r.read())
    if sha256 and hashlib.sha256(open(destino, "rb").read()).hexdigest() != sha256.lower():
        raise ValueError("O arquivo baixado não confere (checksum).")
    subprocess.Popen([destino, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"])
