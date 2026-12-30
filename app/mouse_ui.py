from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import *
from .mouse import Clicador, NOMES, novo_mouse

def _retangulo(x, y, w, h, r):
    p = QPainterPath(); p.addRoundedRect(QRectF(x, y, w, h), r, r); return p

class MouseDesenho(QWidget):
    """Mouse desenhado: clique num botão para escolher qual será repetido."""
    escolhido = Signal(str)

    def __init__(self):
        super().__init__()
        self.setFixedSize(300, 400); self.setMouseTracking(True)
        self.atual, self.sobre = "esquerdo", None
        self.corpo = _retangulo(70, 20, 160, 350, 75)
        def parte(x, y, w, h):
            p = QPainterPath(); p.addRect(QRectF(x, y, w, h)); return self.corpo.intersected(p)
        self.partes = {"meio": _retangulo(138, 55, 24, 62, 10), "voltar": _retangulo(46, 230, 26, 48, 8),
                       "avancar": _retangulo(46, 175, 26, 48, 8),
                       "esquerdo": parte(70, 20, 78, 140), "direito": parte(152, 20, 78, 140)}

    def onde(self, pos):
        return next((n for n, p in self.partes.items() if p.contains(pos)), None)

    def mouseMoveEvent(self, e):
        self.sobre = self.onde(e.position()); self.update()
        self.setCursor(Qt.PointingHandCursor if self.sobre else Qt.ArrowCursor)

    def mousePressEvent(self, e):
        if (n := self.onde(e.position())) and e.button() == Qt.LeftButton:
            self.atual = n; self.escolhido.emit(n); self.update()

    def definir(self, nome):
        self.atual = nome; self.update()

    def paintEvent(self, _):
        d = QPainter(self); d.setRenderHint(QPainter.Antialiasing)
        d.setPen(QPen(QColor("#4a3731"), 2)); d.setBrush(QColor("#1a1412")); d.drawPath(self.corpo)
        for nome, p in self.partes.items():
            cor = "#e8923a" if nome == self.atual else ("#7a3a1c" if nome == self.sobre else "#2a211e")
            d.setBrush(QColor(cor)); d.setPen(QPen(QColor("#7a5640"), 1)); d.drawPath(p)
        d.setPen(QColor("#e8ddd4")); d.setFont(QFont("Segoe UI", 9))
        d.drawText(QRectF(0, 378, 300, 20), Qt.AlignCenter, NOMES[self.atual])

class AbaMouse(QWidget):
    CAMPOS = [("nome", "Nome"), ("hotkey", "Hotkey liga/desliga (ex.: f9)"), ("ativo", "Ativo (hotkey ligada)"),
              ("intervalo_ms", "Intervalo entre cliques (ms)"), ("variacao_ms", "Variação aleatória (± ms)"),
              ("cliques", "Total de cliques (0 = infinito)"), ("atraso", "Atraso inicial (segundos)")]

    def __init__(self, janela):
        super().__init__()
        self.j, self.clicador, self.carregando, self.w = janela, Clicador(), False, {}
        h = QHBoxLayout(self); h.setSpacing(16)
        def cartao(titulo):
            f = QFrame(); f.setObjectName("cartao"); v = QVBoxLayout(f)
            t = QLabel(titulo); t.setObjectName("titulo"); v.addWidget(t); return f, v
        caixa, e = cartao("Macros de mouse"); caixa.setFixedWidth(260); h.addWidget(caixa)
        self.lista = QListWidget(); e.addWidget(self.lista, 1)
        for t, f, n in [("+ Novo", self.novo, "primario"), ("Excluir", self.excluir, "perigo")]:
            b = QPushButton(t); b.setObjectName(n); b.clicked.connect(lambda *_, f=f: f()); e.addWidget(b)
        caixa, m = cartao("Escolha o botão"); h.addWidget(caixa, 1)
        self.desenho = MouseDesenho(); self.desenho.escolhido.connect(self.escolheu)
        m.addWidget(self.desenho, 0, Qt.AlignHCenter); m.addStretch()
        caixa, d = cartao("Configuração"); caixa.setFixedWidth(400); h.addWidget(caixa)
        form = QFormLayout(); d.addLayout(form)
        for chave, rotulo in self.CAMPOS:
            base = novo_mouse()[chave]
            if isinstance(base, bool):
                w = QCheckBox(); w.toggled.connect(self.editou)
            elif isinstance(base, float):
                w = QDoubleSpinBox(); w.setRange(0, 3600); w.valueChanged.connect(self.editou)
            elif isinstance(base, int):
                w = QSpinBox(); w.setRange(0, 10 ** 7); w.valueChanged.connect(self.editou)
            else:
                w = QLineEdit(); w.textChanged.connect(self.editou)
            self.w[chave] = w; form.addRow(rotulo, w)
        self.estado = QLabel("Parado"); d.addWidget(self.estado)
        for t, f, n in [("Iniciar", self.iniciar, "primario"), ("Parar", self.clicador.parar, "perigo")]:
            b = QPushButton(t); b.setObjectName(n); b.clicked.connect(lambda *_, f=f: f()); d.addWidget(b)
        dica = QLabel("Os cliques acontecem onde o cursor estiver. Aperte Iniciar e, durante o atraso inicial, leve o mouse ao alvo.")
        dica.setWordWrap(True); d.addWidget(dica); d.addStretch()
        self.lista.currentRowChanged.connect(lambda *_: self.mostrar())
        t = QTimer(self); t.timeout.connect(self.atualizar); t.start(250)
        self.recarregar()

    def itens(self):
        return self.j.dados["mouse"]

    def atual(self):
        i = self.lista.currentRow()
        return self.itens()[i] if 0 <= i < len(self.itens()) else None

    def recarregar(self, linha=0):
        self.lista.blockSignals(True); self.lista.clear()
        self.lista.addItems([x["nome"] for x in self.itens()]); self.lista.blockSignals(False)
        self.lista.setCurrentRow(min(linha, len(self.itens()) - 1)); self.mostrar()

    def mostrar(self):
        m = self.atual()
        self.carregando = True
        for chave, w in self.w.items():
            w.setEnabled(bool(m))
            if not m:
                continue
            if isinstance(w, QCheckBox): w.setChecked(m[chave])
            elif isinstance(w, QLineEdit): w.setText(m[chave])
            else: w.setValue(m[chave])
        self.desenho.setEnabled(bool(m))
        if m:
            self.desenho.definir(m["botao"])
        self.carregando = False

    def editou(self, *_):
        m = self.atual()
        if self.carregando or not m:
            return
        for chave, w in self.w.items():
            m[chave] = w.isChecked() if isinstance(w, QCheckBox) else (w.text() if isinstance(w, QLineEdit) else w.value())
        if item := self.lista.currentItem():
            item.setText(m["nome"])
        self.j.atraso_salvar.start()

    def escolheu(self, botao):
        if m := self.atual():
            m["botao"] = botao; self.j.atraso_salvar.start()

    def novo(self):
        self.itens().append(novo_mouse()); self.recarregar(len(self.itens()) - 1); self.j.atraso_salvar.start()

    def excluir(self):
        if m := self.atual():
            if self.clicador.ident == m["id"]:
                self.clicador.parar()
            self.itens().remove(m); self.recarregar(); self.j.atraso_salvar.start()

    def iniciar(self):
        if (m := self.atual()) and (erro := self.clicador.iniciar(m)):
            QMessageBox.warning(self, "Auto clique", erro)

    def por_id(self, ident):
        if m := next((x for x in self.itens() if x["id"] == ident), None):
            if erro := self.clicador.alternar(m):
                self.estado.setText(erro)
            return True
        return False

    def atualizar(self):
        self.estado.setText(self.clicador.status() or "Parado")
