import math, struct, time, uuid, wave
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtWidgets import *
from .salvamento import ARQUIVO

def novo_lembrete():
    return {"id": uuid.uuid4().hex, "nome": "Postar service", "aviso": "Hora de postar o service!",
            "minutos": 15.0, "ativo": False, "copiar": "", "link": "", "som": "", "volume": 70, "duracao": 20, "auto_copiar": False}

def som_padrao():
    arq = ARQUIVO.parent / "alarme.wav"
    if not arq.exists():
        arq.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(arq), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
            w.writeframes(b"".join(struct.pack("<h", int(16000 * math.sin(i * 0.25))) for i in range(11000)))
    return str(arq)

class Popup(QWidget):
    def __init__(self, l, fim):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.fim = fim
        v = QVBoxLayout(self)
        texto = QLabel(f'{l["nome"]}\n{l["aviso"]}'); texto.setTextFormat(Qt.PlainText); texto.setWordWrap(True)
        v.addWidget(texto)
        linha = QHBoxLayout(); v.addLayout(linha)
        def botao(t, f):
            b = QPushButton(t); b.clicked.connect(lambda *_: f()); linha.addWidget(b)
        botao("Copiar texto", lambda: QApplication.clipboard().setText(l["copiar"]))
        url = QUrl(l["link"])
        if url.scheme() in ("http", "https"):
            botao("Abrir link", lambda: QDesktopServices.openUrl(url))
        botao("Adiar 5 min", lambda: self.encerrar(5))
        botao("Adiar 10 min", lambda: self.encerrar(10))
        botao("Postei (reiniciar)", lambda: self.encerrar(l["minutos"]))
        if l["duracao"]:
            QTimer.singleShot(l["duracao"] * 1000, self, lambda: self.encerrar(None))

    def encerrar(self, minutos):
        if self.fim:
            self.fim(minutos); self.fim = None
        self.close()

class AbaLembretes(QWidget):
    ROTULOS = {"nome": "Nome", "aviso": "Texto do aviso", "minutos": "Repetir a cada (minutos)", "ativo": "Ativo",
               "copiar": "Texto para copiar", "link": "Link (https://...)", "som": "Som .wav (vazio = padrão)",
               "volume": "Volume (0-100)", "duracao": "Pop-up some em (s, 0 = fica)",
               "auto_copiar": "Copiar o texto automaticamente ao tocar"}

    def __init__(self, janela):
        super().__init__()
        self.j, self.vence, self.popups, self.carregando = janela, {}, {}, False
        self.pausados = {}
        h = QHBoxLayout(self); esq = QVBoxLayout(); h.addLayout(esq, 1)
        self.lista = QListWidget(); esq.addWidget(self.lista)
        for t, f in [("Novo lembrete", self.novo), ("Excluir", self.excluir), ("Testar aviso", self.testar), ("Copiar texto", self.copiar),
                     ("Postei agora", self.reiniciar), ("Pausar / Continuar", self.pausar), ("Reiniciar tempo", self.reiniciar)]:
            b = QPushButton(t); b.clicked.connect(lambda *_, f=f: f()); esq.addWidget(b)
        form = QFormLayout(); h.addLayout(form, 2)
        self.w = {}
        for k, rotulo in self.ROTULOS.items():
            v = novo_lembrete()[k]
            if isinstance(v, bool):
                w = QCheckBox(); w.toggled.connect(self.editou)
            elif isinstance(v, (int, float)):
                w = QSpinBox() if isinstance(v, int) else QDoubleSpinBox()
                w.setRange(0 if k != "minutos" else 0.1, 100 if k == "volume" else 100000)
                w.valueChanged.connect(self.editou)
            else:
                w = QLineEdit(); w.textChanged.connect(self.editou)
            self.w[k] = w; form.addRow(rotulo, w)
        self.lista.currentRowChanged.connect(lambda *_: self.mostrar())
        t = QTimer(self); t.timeout.connect(self.tique); t.start(500)
        self.recarregar()

    def itens(self):
        return self.j.dados["lembretes"]

    def atual(self):
        i = self.lista.currentRow()
        return self.itens()[i] if 0 <= i < len(self.itens()) else None

    def recarregar(self, i=0):
        self.lista.clear(); self.lista.addItems([l["nome"] for l in self.itens()])
        self.lista.setCurrentRow(i); self.mostrar()

    def mostrar(self):
        l = self.atual()
        self.carregando = True
        for k, w in self.w.items():
            w.setEnabled(bool(l))
            if not l: continue
            if isinstance(w, QCheckBox): w.setChecked(l[k])
            elif isinstance(w, QLineEdit): w.setText(l[k])
            else: w.setValue(l[k])
        self.carregando = False

    def editou(self, *_):
        l = self.atual()
        if self.carregando or not l:
            return
        antes = (l["minutos"], l["ativo"])
        for k, w in self.w.items():
            if isinstance(w, QCheckBox): l[k] = w.isChecked()
            elif isinstance(w, QLineEdit): l[k] = w.text()
            else: l[k] = w.value()
        if antes != (l["minutos"], l["ativo"]):
            self.vence.pop(l["id"], None); self.pausados.pop(l["id"], None)
        self.j.atraso_salvar.start()

    def novo(self):
        self.itens().append(novo_lembrete()); self.recarregar(len(self.itens()) - 1); self.j.atraso_salvar.start()

    def excluir(self):
        if l := self.atual():
            self.itens().remove(l); self.recarregar(); self.j.atraso_salvar.start()

    def testar(self):
        if l := self.atual():
            self.avisar(l)

    def copiar(self):
        if l := self.atual():
            QApplication.clipboard().setText(l["copiar"])

    def fechar(self, ident):
        if p := self.popups.pop(ident, None):
            p[0].fim = None; p[0].close()

    def reiniciar(self):
        if l := self.atual():
            self.fechar(l["id"]); self.pausados.pop(l["id"], None)
            self.vence[l["id"]] = time.time() + l["minutos"] * 60

    def pausar(self):
        if not (l := self.atual()) or not l["ativo"]:
            return
        i = l["id"]
        if i in self.pausados:
            self.vence[i] = time.time() + self.pausados.pop(i)
        else:
            falta = self.vence.get(i, time.time() + l["minutos"] * 60) - time.time()
            self.pausados[i] = max(0, min(falta, l["minutos"] * 60))
            self.fechar(i)

    def avisar(self, l):
        if l["auto_copiar"]:
            QApplication.clipboard().setText(l["copiar"])
        if p := self.popups.get(l["id"]):
            p[0].fim = None; p[0].close()
        def fim(minutos):
            self.vence[l["id"]] = float("inf") if minutos is None else time.time() + minutos * 60
            self.popups.pop(l["id"], None)
        som = QSoundEffect(self)
        som.setSource(QUrl.fromLocalFile(l["som"] or som_padrao()))
        som.setVolume(l["volume"] / 100); som.play()
        p = Popup(l, fim); self.popups[l["id"]] = (p, som)
        p.adjustSize()
        tela = QApplication.primaryScreen().availableGeometry()
        p.move(tela.right() - p.width() - 16, tela.bottom() - p.height() - 16 - 130 * (len(self.popups) - 1))
        p.show()

    def tique(self):
        agora = time.time()
        for i, l in enumerate(self.itens()):
            texto = l["nome"]
            if l["ativo"]:
                falta = self.vence.setdefault(l["id"], agora + l["minutos"] * 60) - agora
                if l["id"] in self.pausados:
                    resto = int(self.pausados[l["id"]])
                    texto += f" · pausado {resto // 60:02}:{resto % 60:02}"
                elif falta == float("inf"):
                    texto += " · poste e clique em Postei"
                elif l["id"] in self.popups:
                    texto += " · avisando"
                elif falta <= 0:
                    self.avisar(l)
                else:
                    texto += f" · {int(falta // 60):02}:{int(falta % 60):02}"
            if item := self.lista.item(i):
                item.setText(texto)
