import uuid
from PySide6.QtCore import QSize, QTimer
from PySide6.QtWidgets import *

class AbaTextos(QWidget):
    """Biblioteca de textos prontos: um clique em Copiar e pronto."""
    def __init__(self, janela):
        super().__init__()
        self.j, self.carregando = janela, False
        h = QHBoxLayout(self); h.setSpacing(16)
        esq = QVBoxLayout(); h.addLayout(esq, 1)
        self.lista = QListWidget(); self.lista.setSpacing(2); esq.addWidget(self.lista, 1)
        for t, f, n in [("+ Novo texto", self.novo, "primario"), ("Excluir", self.excluir, "perigo")]:
            b = QPushButton(t); b.setObjectName(n); b.clicked.connect(lambda *_, f=f: f()); esq.addWidget(b)
        dire = QVBoxLayout(); h.addLayout(dire, 2)
        self.nome = QLineEdit(); self.nome.setPlaceholderText("Nome do texto (ex.: WTS Sekhemas)")
        self.corpo = QPlainTextEdit(); self.corpo.setPlaceholderText("Escreva ou cole o texto aqui")
        dire.addWidget(self.nome); dire.addWidget(self.corpo, 1)
        self.copiar_btn = QPushButton("Copiar texto"); self.copiar_btn.setObjectName("primario")
        self.copiar_btn.clicked.connect(lambda *_: self.copiar(self.atual())); dire.addWidget(self.copiar_btn)
        self.nome.textChanged.connect(self.editou); self.corpo.textChanged.connect(self.editou)
        self.lista.currentRowChanged.connect(lambda *_: self.mostrar())
        self.recarregar()

    def itens(self):
        return self.j.dados["textos"]

    def atual(self):
        i = self.lista.currentRow()
        return self.itens()[i] if 0 <= i < len(self.itens()) else None

    def recarregar(self, linha=0):
        self.lista.blockSignals(True); self.lista.clear()
        for t in self.itens():
            item = QListWidgetItem(); item.setSizeHint(QSize(0, 54)); self.lista.addItem(item)
            w = QWidget(); l = QHBoxLayout(w); l.setContentsMargins(10, 6, 10, 6)
            b = QPushButton("Copiar"); b.setFixedSize(88, 34); b.setStyleSheet("padding:0"); b.setToolTip("Copiar este texto")
            b.clicked.connect(lambda *_, t=t, b=b: self.copiar(t, b))
            l.addWidget(QLabel(t["nome"] or "(sem nome)"), 1); l.addWidget(b)
            self.lista.setItemWidget(item, w)
        self.lista.blockSignals(False)
        self.lista.setCurrentRow(min(linha, len(self.itens()) - 1)); self.mostrar()

    def mostrar(self):
        t = self.atual()
        self.carregando = True
        for w in (self.nome, self.corpo, self.copiar_btn):
            w.setEnabled(bool(t))
        self.nome.setText(t["nome"] if t else ""); self.corpo.setPlainText(t["texto"] if t else "")
        self.carregando = False

    def editou(self, *_):
        t = self.atual()
        if self.carregando or not t:
            return
        t["nome"], t["texto"] = self.nome.text(), self.corpo.toPlainText()
        if rotulo := self.lista.itemWidget(self.lista.currentItem()).findChild(QLabel):
            rotulo.setText(t["nome"] or "(sem nome)")
        self.j.atraso_salvar.start()

    def copiar(self, t, botao=None):
        if not t:
            return
        QApplication.clipboard().setText(t["texto"])
        for b in filter(None, (botao, self.copiar_btn)):
            antes = b.text(); b.setText("Copiado!")
            QTimer.singleShot(1200, lambda b=b, antes=antes: b.setText(antes))

    def novo(self):
        self.itens().append({"id": uuid.uuid4().hex, "nome": "Novo texto", "texto": ""})
        self.recarregar(len(self.itens()) - 1); self.j.atraso_salvar.start()

    def excluir(self):
        if (t := self.atual()) and QMessageBox.question(self, "Excluir", f'Excluir "{t["nome"]}"?') == QMessageBox.Yes:
            self.itens().remove(t); self.recarregar(); self.j.atraso_salvar.start()
