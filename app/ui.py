import ctypes, json, sys, threading
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import *
from . import atalhos, core, salvamento
from .executor import Executor
from .lembretes_ui import AbaLembretes
from .relics_ui import AbaRelics
from .textos_ui import AbaTextos
from . import atualizador
from .versao import VERSAO
from .mouse_ui import AbaMouse

ESCURO = """
QWidget{background:#171411;color:#e4dccd;font-family:'Segoe UI';font-size:13px}
QLabel,QCheckBox{background:transparent}
QFrame#cartao{background:#1e1a16;border:1px solid #332c24;border-radius:10px}
QFrame#cartao QWidget{background-color:#1e1a16}
QLabel#marca{font:bold 19px Georgia;color:#f0e6d2;padding:0 26px 0 14px}
QLabel#titulo{font:bold 17px Georgia;color:#f0e6d2}
QLabel#secao{color:#d8a45f;font:bold 12px Georgia;padding-top:14px}
QLabel#altar{color:#d8a45f;font:bold 20px Georgia}
QLineEdit,QPlainTextEdit,QSpinBox,QDoubleSpinBox,QComboBox{background:#14110e;border:1px solid #3a3228;border-radius:8px;padding:7px}
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus{border-color:#d8a45f}
QListWidget{background:transparent;border:0;outline:0}
QListWidget::item{padding:9px 8px;border-radius:6px}
QListWidget::item:hover{background:#28221b}
QListWidget::item:selected{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #53391f,stop:1 #241d16);color:#fbe3b8}
QPushButton{background:#1f1b17;border:1px solid #40372c;border-radius:8px;padding:8px 15px}
QPushButton:hover{border-color:#d8a45f;color:#fbe3b8}
QPushButton#primario,QPushButton#mais{background:#3a2616;border:1px solid #c98a4a;color:#fbe3b8;font-weight:bold}
QPushButton#mais{padding:0;font-size:18px}
QPushButton#perigo{color:#e88a7a;border-color:#5c302a}
QTabWidget::pane{border:0;border-top:1px solid #332c24}
QTabBar::tab{background:transparent;padding:15px 16px;color:#a89d8a;font-family:Georgia;border-bottom:2px solid transparent}
QTabBar::tab:hover{color:#f0e6d2}
QTabBar::tab:selected{color:#f6dcae;border-bottom:2px solid #d8a45f}
QScrollArea{border:0}
QScrollBar:vertical{background:transparent;width:8px}
QScrollBar::handle:vertical{background:#4a4034;border-radius:4px;min-height:30px}
QScrollBar::add-line,QScrollBar::sub-line{height:0}
QStatusBar{color:#a89d8a;border-top:1px solid #332c24}
QToolTip{background:#14110e;color:#eee4d2;border:1px solid #d8a45f;padding:7px}
"""

CAMPOS = [  # chave, rótulo, só para trade
    ("nome", "Nome", False), ("ativo", "Ativo (hotkey ligada)", False), ("hotkey", "Hotkey (ex.: f6)", False),
    ("canais", "Canais (um por linha; # desativa; 3*2 repete o /trade 2x)", True), ("comando", "Comando para trocar de canal", True),
    ("prefixo", "Prefixo da mensagem", True), ("mensagem", "Mensagem / comando", False),
    ("intervalo", "Espera até o próximo canal (segundos)", False), ("espera_ms", "Espera após trocar de canal (ms)", True),
    ("repetir_troca", "Repetir o /trade (padrão dos canais)", True),
    ("repetir_msg", "Enviar a mensagem (vezes por canal)", True),
    ("entre_msg_ms", "Espera entre mensagens repetidas (ms)", True),
    ("chat_ms", "Espera após abrir o chat (ms)", False),
    ("antes_enviar_ms", "Espera entre digitar e Enter (ms)", False),
    ("abrir", "Tecla para abrir o chat", False), ("enviar", "Tecla para enviar", False),
    ("ciclos", "Ciclos/repetições (0 = até parar)", False), ("aleatorio", "Ordem aleatória", True),
    ("atraso", "Atraso inicial (segundos)", False), ("colar", "Colar pela área de transferência", False)]

class Janela(QMainWindow):
    atalho = Signal(str)
    atualizacao = Signal(object)

    def __init__(self):
        super().__init__()
        self.dados, aviso = salvamento.carregar()
        self.exe, self.carregando, self.widgets = Executor(), False, {}
        self.setWindowTitle("Covil do Service")
        self.resize(1280, 820)
        abas = QTabWidget()
        self.setCentralWidget(abas)
        marca = QLabel("\u2756 Covil do Service"); marca.setObjectName("marca")
        abas.setCornerWidget(marca, Qt.TopLeftCorner)

        pagina = QWidget(); h = QHBoxLayout(pagina)
        esq, dire = QVBoxLayout(), QVBoxLayout()
        h.addLayout(esq, 1); h.addLayout(dire, 3)
        self.lista = QListWidget(); esq.addWidget(self.lista)
        for titulo, itens in [("+ Novo macro", [("Anúncio de trade", lambda: self.novo(core.TRADE)),
                                               ("Mensagem rápida", self.nova_rapida),
                                               ("Mensagem repetida", lambda: self.novo(core.REPETIR))]),
                              ("\u22ef Opções", [("Duplicar", self.duplicar), ("Ativar/Desativar", self.alternar),
                                             ("Excluir", self.excluir)])]:
            b = QPushButton(titulo); menu = QMenu(b)
            for texto, acao in itens:
                menu.addAction(texto, lambda *_, a=acao: a())
            b.setMenu(menu); esq.addWidget(b)
        miolo = QWidget(); self.form = QFormLayout(miolo)
        self.form.setVerticalSpacing(9); self.form.setHorizontalSpacing(18)
        padrao = core.novo_macro()
        for chave, rotulo, _ in CAMPOS:
            v = padrao[chave]
            if isinstance(v, bool):
                w = QCheckBox(); sinal = w.toggled
            elif isinstance(v, (int, float)):
                w = QSpinBox() if isinstance(v, int) else QDoubleSpinBox()
                w.setRange(0, 1000000); sinal = w.valueChanged
            elif chave in ("canais", "mensagem"):
                w = QPlainTextEdit(); w.setMinimumHeight(90); sinal = w.textChanged
            else:
                w = QLineEdit(); sinal = w.textChanged
            sinal.connect(self.editou)
            self.widgets[chave] = w
            secao = {"nome": "Geral", "canais": "Mensagem", "intervalo": "Tempos", "abrir": "Teclas e opções"}.get(chave)
            if secao:
                t = QLabel(secao); t.setObjectName("secao"); self.form.addRow(t)
                if chave == "abrir":
                    self.secao_teclas = t
            self.form.addRow(rotulo, w)
        rolagem = QScrollArea(); rolagem.setWidgetResizable(True); rolagem.setWidget(miolo)
        self.avancado = QCheckBox("Mostrar opções avançadas")
        self.avancado.toggled.connect(lambda *_: self.mostrar())
        dire.addWidget(self.avancado); dire.addWidget(rolagem, 3)
        self.previa = QLabel(); self.previa.setWordWrap(True)
        self.previa.hide()
        barra = QHBoxLayout(); dire.addLayout(barra)
        for t, f in [("Iniciar", self.iniciar), ("Pausar/Continuar", self.exe.pausar), ("Parar", self.exe.parar),
                     ("Testar 1 canal", lambda: self.iniciar(True))]:
            self.botao(barra, t, f)
        self.log = QPlainTextEdit(); self.log.setReadOnly(True); self.log.setMaximumHeight(90); self.log.setPlaceholderText("Histórico de envios")
        dire.addWidget(self.log)
        self.textos = AbaTextos(self)
        sub = QTabWidget(); sub.addTab(pagina, "Macros"); sub.addTab(self.textos, "Textos")
        abas.addTab(sub, "MACROS")
        self.mouse = AbaMouse(self); abas.addTab(self.mouse, "MOUSE")

        self.lembretes, self.relics = AbaLembretes(self), None
        self.atraso_salvar = QTimer(self, singleShot=True, interval=600)
        self.relics = AbaRelics(self)
        abas.addTab(self.lembretes, "LEMBRETES"); abas.addTab(self.relics, "SEKHEMAS")

        conf = QWidget(); f = QFormLayout(conf)
        for chave, rotulo in [("emergencia", "Hotkey de emergência"), ("pausa", "Hotkey de pausar/continuar")]:
            w = QLineEdit(self.dados["config"][chave])
            w.textChanged.connect(lambda v, k=chave: self.mudar_config(k, v))
            f.addRow(rotulo, w)
        tema = QCheckBox(); tema.setChecked(self.dados["config"]["escuro"])
        tema.toggled.connect(lambda v: self.mudar_config("escuro", v))
        f.addRow("Tema escuro", tema)
        f.addRow("Versão", QLabel(VERSAO))
        self.botao(f, "Buscar atualização", lambda: self.buscar_atualizacao(False))
        prio = QCheckBox(); prio.setChecked(self.dados["config"]["prioridade"])
        prio.setToolTip("As teclas configuradas deixam de funcionar nos outros programas enquanto o app estiver aberto.")
        prio.toggled.connect(lambda v: self.mudar_config("prioridade", v))
        f.addRow("Prioridade sobre outros apps", prio)
        self.botao(f, "Exportar backup", self.exportar); self.botao(f, "Importar backup", self.importar)
        abas.addTab(conf, "CONFIGURAÇÕES")

        self.atraso_salvar.timeout.connect(self.aplicar)
        self.atalho.connect(self.por_hotkey)
        self.atualizacao.connect(self.oferecer_atualizacao)
        QTimer.singleShot(4000, lambda: self.buscar_atualizacao(True))
        self.lista.currentRowChanged.connect(self.mostrar)
        relogio = QTimer(self); relogio.timeout.connect(self.atualizar); relogio.start(100)
        self.tema(); self.listar(); self.aplicar()
        if aviso:
            QMessageBox.warning(self, "Aviso", aviso)

    def botao(self, layout, texto, acao):
        b = QPushButton(texto)
        b.setObjectName({"Iniciar": "primario", "Novo trade": "primario", "Parar": "perigo", "Excluir": "perigo"}.get(texto, ""))
        b.clicked.connect(lambda *_: acao())
        layout.addRow(b) if isinstance(layout, QFormLayout) else layout.addWidget(b)

    def atual(self):
        i = self.lista.currentRow()
        return self.dados["macros"][i] if 0 <= i < len(self.dados["macros"]) else None

    def rotulo(self, m):
        return ("● " if m["ativo"] else "○ ") + m["nome"]

    def listar(self, linha=0):
        self.lista.blockSignals(True)
        self.lista.clear()
        self.lista.addItems([self.rotulo(m) for m in self.dados["macros"]])
        self.lista.blockSignals(False)
        self.lista.setCurrentRow(min(linha, len(self.dados["macros"]) - 1))
        self.mostrar()

    def mostrar(self, *_):
        m = self.atual()
        for w in self.widgets.values():
            w.setEnabled(bool(m))
        if not m:
            return self.previa.clear()
        self.carregando = True
        for chave, _, so_trade in CAMPOS:
            w, v = self.widgets[chave], m[chave]
            if isinstance(w, QCheckBox): w.setChecked(v)
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)): w.setValue(v)
            elif isinstance(w, QPlainTextEdit): w.setPlainText(v)
            else: w.setText(v)
            basicos = {"nome", "ativo", "hotkey", "canais", "mensagem", "intervalo", "repetir_troca", "repetir_msg"}
            if m["tipo"] != core.TRADE:
                basicos |= {"abrir", "ciclos"}
            self.form.setRowVisible(w, (not so_trade or m["tipo"] == core.TRADE)
                                    and (chave in basicos or self.avancado.isChecked()))
        self.carregando = False
        self.form.setRowVisible(self.secao_teclas, m["tipo"] != core.TRADE or self.avancado.isChecked())
        self.previa.setText(core.previa(m))

    def editou(self, *_):
        m = self.atual()
        if self.carregando or not m:
            return
        for chave, w in self.widgets.items():
            if isinstance(w, QCheckBox): m[chave] = w.isChecked()
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)): m[chave] = w.value()
            elif isinstance(w, QPlainTextEdit): m[chave] = w.toPlainText()
            else: m[chave] = w.text()
        self.lista.currentItem().setText(self.rotulo(m))
        self.previa.setText(core.previa(m))
        self.atraso_salvar.start()

    def aplicar(self):
        try:
            salvamento.salvar(self.dados)
            erros = atalhos.registrar(int(self.winId()), self.dados, self.atalho.emit, self.exe.pausar, self.parar_tudo)
        except Exception as e:
            erros = [str(e)]
        admin = hasattr(ctypes, "windll") and ctypes.windll.shell32.IsUserAnAdmin()
        if not admin:
            erros.append("Se a hotkey não funcionar no jogo, execute como administrador.")
        self.statusBar().setToolTip("\n".join(erros))
        self.avisos = " | ".join(erros)

    def atualizar(self):
        self.statusBar().showMessage(f"{self.exe.status}    {self.mouse.clicador.status()}    {self.avisos}")
        while self.exe.log:
            self.log.appendPlainText(self.exe.log.pop(0))

    def iniciar(self, um_so=False, m=None):
        m = m or self.atual()
        if m and (erro := self.exe.iniciar(m, um_so)):
            self.log.appendPlainText(erro)

    def buscar_atualizacao(self, silencioso):
        self.silencioso = silencioso
        threading.Thread(target=lambda: self.atualizacao.emit(atualizador.verificar()), daemon=True).start()

    def oferecer_atualizacao(self, resultado):
        versao, url, sha, erro = resultado
        if not versao:
            if not self.silencioso:
                QMessageBox.information(self, "Atualização", erro or "Você já está na versão mais recente.")
            return
        if QMessageBox.question(self, "Nova versão", f"A versão {versao} está disponível. Atualizar agora?\nSeus dados são mantidos.") != QMessageBox.Yes:
            return
        try:
            atualizador.baixar_e_instalar(url, sha)
        except Exception as e:
            return QMessageBox.warning(self, "Atualização", f"Não foi possível atualizar: {e}")
        self.parar_tudo(); QApplication.quit()

    def parar_tudo(self):
        self.exe.parar(); self.mouse.clicador.parar()

    def por_hotkey(self, ident):
        QApplication.beep()
        if self.mouse.por_id(ident):
            return
        nome = next((m["nome"] for m in self.dados["macros"] if m["id"] == ident), "?")
        self.log.appendPlainText(f"Hotkey recebida: {nome}")
        if self.exe.rodando() and self.exe.macro_id == ident:
            return self.exe.parar()
        self.iniciar(m=next((m for m in self.dados["macros"] if m["id"] == ident), None))

    def novo(self, tipo, base=None):
        self.dados["macros"].append(base or core.novo_macro(tipo))
        self.listar(len(self.dados["macros"]) - 1); self.aplicar()

    def nova_rapida(self):
        m = core.novo_macro(core.REPETIR)
        m.update(nome="Mensagem rápida", ciclos=1, atraso=0.0, mensagem="%obrigado pela run!")
        self.novo(core.REPETIR, m)

    def duplicar(self):
        if m := self.atual():
            novo = core.novo_macro(m["tipo"])
            self.novo(m["tipo"], {**m, "id": novo["id"], "nome": m["nome"] + " (cópia)", "hotkey": ""})

    def excluir(self):
        m = self.atual()
        if m and QMessageBox.question(self, "Excluir", f'Excluir "{m["nome"]}"?') == QMessageBox.Yes:
            if self.exe.macro_id == m["id"]:
                self.exe.parar()
            self.dados["macros"].remove(m); self.listar(); self.aplicar()

    def alternar(self):
        if m := self.atual():
            self.widgets["ativo"].setChecked(not m["ativo"])

    def tema(self):
        QApplication.instance().setStyleSheet(ESCURO if self.dados["config"]["escuro"] else "")

    def mudar_config(self, chave, valor):
        self.dados["config"][chave] = valor
        self.tema(); self.atraso_salvar.start()

    def exportar(self):
        arq, _ = QFileDialog.getSaveFileName(self, "Exportar", "backup.json", "JSON (*.json)")
        if arq:
            try: salvamento.salvar(self.dados, Path(arq))
            except OSError as e: QMessageBox.warning(self, "Erro", str(e))

    def importar(self):
        arq, _ = QFileDialog.getOpenFileName(self, "Importar (substitui tudo)", "", "JSON (*.json)")
        if not arq:
            return
        try:
            novo = salvamento.normalizar(json.loads(Path(arq).read_text(encoding="utf-8")))
        except Exception as e:
            return QMessageBox.warning(self, "Arquivo inválido", str(e))
        self.exe.parar(); self.dados = novo
        self.listar(); self.textos.recarregar(); self.mouse.recarregar(); self.lembretes.vence.clear(); self.lembretes.recarregar(); self.relics.recarregar(); self.tema(); self.aplicar()

    def closeEvent(self, e):
        self.parar_tudo()
        if self.exe.thread:
            self.exe.thread.join(1)
        salvamento.salvar(self.dados)
        e.accept()

def main():
    app = QApplication(sys.argv)
    j = Janela(); j.show()
    sys.exit(app.exec())
