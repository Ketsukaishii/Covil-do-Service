"""Baixa as imagens do poe2db para %APPDATA%/PoEMacros/icones. Só faz downloads."""
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin
from PySide6.QtGui import QImage
from .dados_poe2 import BOONS, AFFLICTIONS
from .salvamento import ARQUIVO

PAGINA = "https://poe2db.tw/us/Trial_of_the_Sekhemas"
CDN = "https://cdn.poe2db.tw/image/Art/2DItems/Relics/"
RELICS = {"Urn": "Base1x2", "Amphora": "Base1x3", "Vase": "Base1x4", "Seal": "Base2x1",
          "Coffer": "Base2x2", "Tapestry": "Base3x1", "Incense": "Base4x1",
          "The Changing Seasons": "Unique2x1", "The Peacemaker's Draught": "Unique1x3",
          "The Desperate Alliance": "Unique1x4", "The Burden of Leadership": "Unique3x1",
          "The Last Flame": "Unique4x1"}

def _norm(t):
    return " ".join(t.replace("\u2019", "'").split()).lower()

class Leitor(HTMLParser):
    """Liga cada nome de boon/affliction à última imagem que aparece antes dele."""
    def __init__(self):
        super().__init__()
        self.nomes = {_norm(n): n for n, _, _ in BOONS + AFFLICTIONS}
        self.achados, self.img, self.na_secao = {}, None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id") == "Boon":
            self.na_secao, self.img = True, None
        if tag == "img":
            self.img = a.get("data-src") or a.get("src")

    def handle_data(self, texto):
        nome = self.nomes.get(_norm(texto))
        if self.na_secao and nome and self.img:
            self.achados.setdefault(nome, urljoin(PAGINA, self.img))

def _abrir(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PoEMacros"})
    with urllib.request.urlopen(pedido, timeout=20) as r:
        return r.read()

def _salvar(nome, url):
    img = QImage()
    pasta = ARQUIVO.parent / "icones"
    pasta.mkdir(parents=True, exist_ok=True)
    return img.loadFromData(_abrir(url)) and img.save(str(pasta / f"{nome}.png"))

def baixar_tudo():
    """Retorna um texto com o resultado."""
    alvos = {n: f"{CDN}Relic{arq}.webp" for n, arq in RELICS.items()}
    erros = []
    try:
        leitor = Leitor()
        leitor.feed(_abrir(PAGINA).decode("utf-8", "replace"))
        alvos.update(leitor.achados)
        faltam = [n for n in leitor.nomes.values() if n not in leitor.achados]
        if faltam:
            erros.append(f"{len(faltam)} sem imagem na página: {', '.join(faltam[:8])}")
    except Exception as e:
        erros.append(f"Não consegui ler a página: {e}")
    ok = 0
    for nome, url in alvos.items():
        try:
            ok += bool(_salvar(nome, url))
        except Exception as e:
            erros.append(f"{nome}: {e}")
    return "\n".join([f"{ok} imagens baixadas."] + erros[:6])
