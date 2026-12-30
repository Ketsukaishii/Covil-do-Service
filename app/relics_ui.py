import os, sys, threading, uuid
from pathlib import Path
from PySide6.QtCore import Qt, QMimeData, QRect, QSize, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import *
from .dados_poe2 import *
from .salvamento import ARQUIVO

PASTA = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "icones"
CANTOS = [[0, 4], [3, 0]]
T = 74  # tamanho da casa

def imagem(nome):
    """Ícone do usuário (AppData) tem prioridade sobre o que vem no app."""
    for pasta in (ARQUIVO.parent / "icones", PASTA):
        arq = pasta / f"{nome}.png"
        if arq.exists():
            return QPixmap(str(arq))
    return QPixmap()

def icone(nome):
    p = imagem(nome)
    if p.isNull():
        p = QPixmap(48, 48); p.fill(QColor("#3b3226"))
        d = QPainter(p); d.setPen(QColor("#e8c77a")); d.setFont(QFont("Arial", 13, QFont.Bold))
        d.drawText(p.rect(), Qt.AlignCenter, "".join(x[0] for x in nome.split()[:2])); d.end()
    return QIcon(p)

def novo_setup(nome="Meu setup"):
    return {"nome": nome, "relics": [], "bloqueadas": [[0, 4], [3, 0]], "boons": [], "afflictions": []}

def casas(base, l, c):
    w, h, _ = BASES[base]
    return [[l + y, c + x] for y in range(h) for x in range(w)]

def cabe(setup, base, l, c):
    ocupadas = setup["bloqueadas"] + [p for r in setup["relics"] for p in casas(r["base"], r["l"], r["c"])]
    return all(p[0] < 4 and p[1] < 5 and p not in ocupadas for p in casas(base, l, c))

def arrumar(setup):
    """Deixa só 1 prefixo (posição 0) e 1 sufixo (posição 1) válidos para o tamanho."""
    for x in setup["relics"]:
        classe = BASES[x["base"]][2]
        validos = {m[0] for m in MODS if m[classe + 1]} if not x["unica"] else set()
        novos = [["", 0], ["", 0]]
        for nome, v in x["mods"]:
            i = 0 if nome in PREFIXOS else 1
            if nome in validos and not novos[i][0]:
                novos[i] = [nome, v]
        x["mods"] = novos
    return setup

class Paleta(QListWidget):
    def startDrag(self, _):
        if item := self.currentItem():
            dados = QMimeData(); dados.setText(item.data(Qt.UserRole))
            drag = QDrag(self); drag.setMimeData(dados)
            drag.setPixmap(item.icon().pixmap(64, 64)); drag.exec(Qt.CopyAction)

class Altar(QWidget):
    def __init__(self, aba):
        super().__init__()
        self.aba, self.arrastando = aba, None
        self.setFixedSize(5 * T + 20, 4 * T + 20)
        self.setAcceptDrops(True)

    def casa(self, pos):
        x, y = int(pos.x()) - 10, int(pos.y()) - 10
        return (y // T, x // T) if 0 <= x < 5 * T and 0 <= y < 4 * T else None

    def paintEvent(self, _):
        d = QPainter(self); s = self.aba.setup()
        d.fillRect(self.rect(), QColor("#151211"))
        for l in range(4):
            for c in range(5):
                r = QRect(10 + c * T, 10 + l * T, T, T)
                trancada = [l, c] in s["bloqueadas"]
                d.fillRect(r, QColor("#2a2420" if trancada else "#14142e"))
                d.setPen(QColor("#6b5530")); d.drawRect(r)
                if trancada:
                    d.setPen(QColor("#a58a55")); d.setFont(QFont("Segoe UI Symbol", 26))
                    d.drawText(r, Qt.AlignCenter, "❖" if [l, c] in CANTOS else "🔒")
        for i, x in enumerate(s["relics"]):
            w, h, _ = BASES[x["base"]]
            r = QRect(10 + x["c"] * T, 10 + x["l"] * T, w * T, h * T).adjusted(3, 3, -3, -3)
            d.fillRect(r, QColor("#4a2020" if x["unica"] else "#191940"))
            p = imagem(x["unica"]) if x["unica"] else QPixmap()
            if p.isNull():
                p = imagem(x["base"])
            if not p.isNull():
                p = p.scaled(r.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                d.drawPixmap(r.center().x() - p.width() // 2, r.center().y() - p.height() // 2, p)
            d.setPen(QPen(QColor("#ffd97a" if i == self.aba.sel else "#8a7040"), 3 if i == self.aba.sel else 1))
            d.drawRect(r)
            d.setPen(QColor("#f0e0b0")); d.setFont(QFont("Arial", 9, QFont.Bold))
            d.drawText(r.adjusted(3, 2, -3, -2), Qt.AlignBottom | Qt.AlignHCenter | Qt.TextWordWrap, x.get("nome") or x["unica"] or x["base"])

    def relic_em(self, casa):
        for i, x in enumerate(self.aba.setup()["relics"]):
            if list(casa) in casas(x["base"], x["l"], x["c"]):
                return i

    def mousePressEvent(self, e):
        if not (casa := self.casa(e.position())):
            return
        i = self.relic_em(casa)
        if e.button() == Qt.RightButton:
            self.aba.remover(i) if i is not None else self.aba.trancar(*casa)
        elif i is not None:
            x = self.aba.setup()["relics"][i]
            self.arrastando = (casa[0] - x["l"], casa[1] - x["c"])
            self.aba.selecionar(i)
        else:
            self.aba.colocar(self.aba.paleta.currentItem(), *casa)

    def mouseReleaseEvent(self, e):
        casa = self.casa(e.position())
        if self.arrastando and casa and self.aba.sel is not None:
            self.aba.mover(casa[0] - self.arrastando[0], casa[1] - self.arrastando[1])
        self.arrastando = None

    def dragEnterEvent(self, e):
        e.acceptProposedAction()

    def dropEvent(self, e):
        if casa := self.casa(e.position()):
            self.aba.colocar_nome(e.mimeData().text(), *casa)
            e.acceptProposedAction()

class SliderTier(QWidget):
    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0)
        self.barra = QSlider(Qt.Horizontal); self.texto = QLabel()
        v.addWidget(self.barra); v.addWidget(self.texto)
        self.lista, self.escala, self.exato = [], 1, True
        self.barra.valueChanged.connect(lambda *_: self.mostrar())

    def setar(self, nome, classe, faixa):
        if nome:
            self.lista, self.escala, self.exato = tiers(nome, classe, faixa)
            self.barra.setRange(self.lista[0][0], self.lista[-1][1]); self.barra.setValue(self.lista[-1][1])
        else:
            self.lista = []; self.barra.setRange(0, 0)
        self.barra.setEnabled(bool(nome)); self.mostrar()

    def mostrar(self):
        v, n = self.barra.value(), len(self.lista)
        for i, (lo, hi) in enumerate(self.lista):
            if lo <= v <= hi:
                e = self.escala
                aviso = "" if self.exato else " · tier estimado"
                return self.texto.setText(f"{v / e:g}   →   T{n - i} ({lo / e:g} a {hi / e:g}){aviso}")
        self.texto.setText("")

    def value(self):
        return self.barra.value() / self.escala

    def setValue(self, v):
        self.barra.setValue(round(v * self.escala))

class DuasColunas(QListWidget):
    def __init__(self):
        super().__init__()
        self.setFlow(QListView.LeftToRight); self.setWrapping(True); self.setWordWrap(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.setGridSize(QSize(max(150, (self.viewport().width() - 4) // 2), 96))

def cartao(titulo=""):
    f = QFrame(); f.setObjectName("cartao"); v = QVBoxLayout(f)
    if titulo:
        t = QLabel(titulo); t.setObjectName("titulo"); v.addWidget(t)
    return f, v

def botao(layout, texto, acao, nome=""):
    b = QPushButton(texto); b.setObjectName(nome)
    b.clicked.connect(lambda *_: acao()); layout.addWidget(b)
    return b

class Escolha(QDialog):
    """Janela do botão +: busca e marca várias opções."""
    def __init__(self, pai, titulo, dados, atuais):
        super().__init__(pai)
        self.setWindowTitle(titulo); self.resize(520, 600)
        v = QVBoxLayout(self)
        busca = QLineEdit(); busca.setPlaceholderText("Buscar..."); v.addWidget(busca)
        self.lista = QListWidget(); self.lista.setIconSize(QSize(34, 34)); self.lista.setWordWrap(True)
        for nome, tipo, efeito in dados:
            it = QListWidgetItem(icone(nome), f'{nome}  ·  {"Major" if tipo == "M" else "Minor"}\n{efeito}')
            it.setData(Qt.UserRole, nome)
            it.setCheckState(Qt.Checked if nome in atuais else Qt.Unchecked)
            self.lista.addItem(it)
        v.addWidget(self.lista)
        busca.textChanged.connect(self.filtrar)
        botao(v, "Adicionar", self.accept, "primario")

    def filtrar(self, texto):
        for i in range(self.lista.count()):
            it = self.lista.item(i); it.setHidden(texto.lower() not in it.text().lower())

    def marcados(self):
        itens = (self.lista.item(i) for i in range(self.lista.count()))
        return [it.data(Qt.UserRole) for it in itens if it.checkState() == Qt.Checked]

class AbaRelics(QWidget):
    baixado = Signal(str)

    def __init__(self, janela):
        super().__init__()
        self.j, self.sel, self.carregando, self.baixando = janela, None, False, False
        v = QVBoxLayout(self); topo = QHBoxLayout(); v.addLayout(topo)
        self.combo = QComboBox(); topo.addWidget(QLabel("Setup")); topo.addWidget(self.combo, 1)
        for t, f in [("Novo", self.novo), ("Renomear", self.renomear), ("Excluir", self.excluir), ("Baixar imagens", self.baixar)]:
            botao(topo, t, f)
        sub = QTabWidget(); v.addWidget(sub)
        pagina = QWidget(); h = QHBoxLayout(pagina); h.setSpacing(16); sub.addTab(pagina, "Relic Altar")

        caixa, e = cartao("Construtor de relic"); caixa.setFixedWidth(330); h.addWidget(caixa)
        self.tipo = QComboBox()
        for nome in list(BASES) + list(UNICAS):
            self.tipo.addItem(nome if nome in UNICAS else f"{nome} ({BASES[nome][0]}x{BASES[nome][1]})", nome)
        self.nome = QLineEdit(); self.nome.setPlaceholderText("Nome personalizado")
        e.addWidget(QLabel("Tipo")); e.addWidget(self.tipo)
        e.addWidget(QLabel("Nome (opcional)")); e.addWidget(self.nome)
        self.mods = []
        for i, rotulo in enumerate(("Prefixo", "Sufixo")):
            cb, sp = QComboBox(), SliderTier()
            cb.setMinimumContentsLength(14); cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            t = QLabel(rotulo.upper()); t.setObjectName("secao")
            e.addWidget(t); e.addWidget(cb); e.addWidget(sp)
            cb.currentIndexChanged.connect(lambda *_, i=i: self.faixa(i)); self.mods.append((cb, sp))
        e.addSpacing(16)
        botao(e, "Criar relic", self.criar, "primario"); botao(e, "Salvar edição", self.salvar_edicao)
        e.addStretch()

        meio = QVBoxLayout(); meio.setSpacing(16); h.addLayout(meio, 1)
        caixa, m = cartao("Relic Altar"); meio.addWidget(caixa)
        self.altar = Altar(self); m.addWidget(self.altar, 0, Qt.AlignHCenter)
        dica = QLabel("Arraste do inventário. Botão direito tira a relic ou tranca a casa."); dica.setAlignment(Qt.AlignCenter)
        dica.setWordWrap(True); m.addWidget(dica)
        botao(m, "Limpar altar", self.limpar, "perigo")
        caixa, b = cartao("Modificadores ativos"); meio.addWidget(caixa, 1)
        self.buffs = QLabel(); self.buffs.setWordWrap(True); self.buffs.setAlignment(Qt.AlignTop)
        rolagem = QScrollArea(); rolagem.setWidgetResizable(True); rolagem.setWidget(self.buffs); b.addWidget(rolagem)

        caixa, inv = cartao("Inventário"); caixa.setFixedWidth(300); h.addWidget(caixa)
        self.busca = QLineEdit(); self.busca.setPlaceholderText("Buscar relics..."); inv.addWidget(self.busca)
        self.busca.textChanged.connect(lambda *_: self.filtrar())
        self.paleta = Paleta(); self.paleta.setWordWrap(True); self.paleta.setResizeMode(QListView.Adjust)
        self.paleta.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.paleta.setDragEnabled(True); self.paleta.setIconSize(QSize(40, 40))
        self.paleta.itemClicked.connect(self.editar); inv.addWidget(self.paleta, 1)
        botao(inv, "Excluir relic", self.apagar_relic, "perigo")

        pagina = QWidget(); duas = QHBoxLayout(pagina); duas.setSpacing(16); sub.addTab(pagina, "Boons e Afflictions")
        self.areas = {}
        for chave, t, cor in [("boons", "Priorizar", "#8fc98a"), ("afflictions", "Nunca pegar", "#ef6a5a")]:
            caixa, c = cartao(); duas.addWidget(caixa)
            linha = QHBoxLayout(); c.addLayout(linha)
            r = QLabel(t); r.setStyleSheet(f"color:{cor};font:bold 18px Georgia")
            linha.addWidget(r); linha.addStretch()
            botao(linha, "+", lambda k=chave: self.adicionar(k), "mais").setFixedSize(34, 34)
            lw = DuasColunas(); lw.setIconSize(QSize(36, 36)); c.addWidget(lw)
            lw.itemDoubleClicked.connect(lambda it, k=chave: self.tirar(k, it.data(Qt.UserRole)))
            self.areas[chave] = lw
        self.tipo.currentIndexChanged.connect(lambda *_: self.preencher())
        self.combo.currentIndexChanged.connect(lambda *_: self.trocar())
        self.baixado.connect(self.fim_download)
        self.preencher(); self.recarregar()

    def setup(self):
        return self.j.dados["setups"][self.combo.currentIndex()]

    def estoque(self):
        return self.j.dados["estoque"]

    def salvar(self):
        self.j.atraso_salvar.start()

    # --- construtor ---
    def preencher(self, mods=(("", 0), ("", 0))):
        tipo = self.tipo.currentData()
        for i, (cb, sp) in enumerate(self.mods):
            cb.blockSignals(True); cb.clear(); cb.addItem("(nenhum)", None)
            if tipo in BASES:
                classe = BASES[tipo][2]
                for m in MODS:
                    if m[classe + 1] and (m[0] in PREFIXOS) == (i == 0):
                        cb.addItem(m[0], (m[0], m[classe + 1]))
                        if m[0] == mods[i][0]:
                            cb.setCurrentIndex(cb.count() - 1)
            cb.setEnabled(tipo in BASES); cb.blockSignals(False)
            self.faixa(i); sp.setValue(mods[i][1])

    def faixa(self, i):
        cb, sp = self.mods[i]
        dado = cb.currentData()
        sp.setar(dado[0], BASES[self.tipo.currentData()][2], dado[1]) if dado else sp.setar(None, 0, "")

    def formulario(self):
        tipo = self.tipo.currentData()
        unica = tipo if tipo in UNICAS else ""
        mods = [[cb.currentData()[0], sp.value()] if cb.currentData() else ["", 0] for cb, sp in self.mods]
        return {"nome": self.nome.text().strip(), "base": UNICAS[tipo][0] if unica else tipo, "unica": unica, "mods": mods}

    def criar(self):
        self.estoque().append({"id": uuid.uuid4().hex, **self.formulario()})
        self.listar(); self.paleta.setCurrentRow(self.paleta.count() - 1); self.salvar()

    def item_atual(self):
        it = self.paleta.currentItem()
        return next((r for r in self.estoque() if it and r["id"] == it.data(Qt.UserRole)), None)

    def editar(self, *_):
        if r := self.item_atual():
            self.tipo.setCurrentIndex(self.tipo.findData(r["unica"] or r["base"]))
            self.nome.setText(r["nome"]); self.preencher(r["mods"])

    def salvar_edicao(self):
        if not (r := self.item_atual()):
            return
        base_antiga = r["base"]
        r.update(self.formulario())
        for s in self.j.dados["setups"]:
            if r["base"] != base_antiga:  # mudou o formato: sai do altar
                s["relics"] = [x for x in s["relics"] if x.get("id") != r["id"]]
            for x in s["relics"]:
                if x.get("id") == r["id"]:
                    x.update(r)
        self.listar(); self.desenhar(); self.salvar()

    def apagar_relic(self):
        if r := self.item_atual():
            self.estoque().remove(r)
            for s in self.j.dados["setups"]:
                s["relics"] = [x for x in s["relics"] if x.get("id") != r["id"]]
            self.listar(); self.desenhar(); self.salvar()

    def listar(self):
        linha = self.paleta.currentRow(); self.paleta.clear()
        usados = {x.get("id") for x in self.setup()["relics"]}
        for r in self.estoque():
            img = r["unica"] if r["unica"] and not imagem(r["unica"]).isNull() else r["base"]
            texto = r["nome"] or r["unica"] or f'{r["base"]} Relic'
            it = QListWidgetItem(icone(img), ("\u2713 " if r["id"] in usados else "") + texto)
            it.setData(Qt.UserRole, r["id"])
            linhas = [f"{'P' if n in PREFIXOS else 'S'}: {n}: {v:g}" for n, v in r["mods"] if n]
            linhas = linhas or [UNICAS[r["unica"]][1] if r["unica"] else "Sem modificadores"]
            it.setText(it.text() + "\n" + "\n".join(linhas))
            it.setToolTip("\n".join(f"{n}: {v:g}" for n, v in r["mods"] if n) or UNICAS.get(r["unica"], ("", "Sem modificadores"))[1])
            self.paleta.addItem(it)
        self.paleta.setCurrentRow(linha)
        self.filtrar()

    def filtrar(self):
        termo = self.busca.text().lower()
        for i in range(self.paleta.count()):
            it = self.paleta.item(i)
            it.setHidden(termo not in (it.text() + it.toolTip()).lower())

    def limpar(self):
        if QMessageBox.question(self, "Limpar", "Tirar todas as relics do altar?") == QMessageBox.Yes:
            self.setup()["relics"] = []
            self.sel = None
            self.listar(); self.desenhar(); self.salvar()

    # --- altar ---
    def colocar(self, item, l, c):
        if item:
            self.colocar_nome(item.data(Qt.UserRole), l, c)

    def colocar_nome(self, ident, l, c):
        s = self.setup()
        r = next((x for x in self.estoque() if x["id"] == ident), None)
        if not r or any(x.get("id") == ident for x in s["relics"]):
            return
        if r["unica"] and any(x["unica"] for x in s["relics"]):
            return QMessageBox.information(self, "Relic única", "Só uma relic única por run.")
        if cabe(s, r["base"], l, c):
            s["relics"].append({**r, "l": l, "c": c})
            self.sel = len(s["relics"]) - 1
            self.listar(); self.desenhar(); self.salvar()

    def selecionar(self, i):
        self.sel = i; self.desenhar()
        ident = self.setup()["relics"][i].get("id")
        for n, r in enumerate(self.estoque()):
            if r["id"] == ident:
                self.paleta.setCurrentRow(n); self.editar()

    def mover(self, l, c):
        s = self.setup(); r = s["relics"][self.sel]
        resto = {**s, "relics": [x for x in s["relics"] if x is not r]}
        if l >= 0 and c >= 0 and cabe(resto, r["base"], l, c):
            r["l"], r["c"] = l, c
            self.desenhar(); self.salvar()

    def trancar(self, l, c):
        lista = self.setup()["bloqueadas"]
        if [l, c] not in CANTOS:
            lista.remove([l, c]) if [l, c] in lista else lista.append([l, c])
            self.desenhar(); self.salvar()

    def remover(self, i):
        del self.setup()["relics"][i]
        self.sel = None
        self.listar(); self.desenhar(); self.salvar()

    def desenhar(self):
        self.altar.update()
        total, extras = {}, []
        for x in self.setup()["relics"]:
            if x["unica"]:
                extras.append(f'{x["unica"]}: {UNICAS[x["unica"]][1]}')
            for nome, val in x["mods"]:
                if nome:
                    total[nome] = total.get(nome, 0) + val
        linhas = [f"{n}: {v:g}" for n, v in total.items()] + extras
        self.buffs.setText("\n".join(linhas) or "Coloque relics no altar para ver os efeitos.")

    # --- boons e afflictions ---
    def adicionar(self, chave):
        dados = BOONS if chave == "boons" else AFFLICTIONS
        d = Escolha(self, "Adicionar", dados, self.setup()[chave])
        if d.exec():
            self.setup()[chave] = d.marcados(); self.mostrar_areas(); self.salvar()

    def tirar(self, chave, nome):
        self.setup()[chave].remove(nome); self.mostrar_areas(); self.salvar()

    def mostrar_areas(self):
        for chave, dados in (("boons", BOONS), ("afflictions", AFFLICTIONS)):
            lw = self.areas[chave]; lw.clear()
            info = {n: e for n, _, e in dados}
            for nome in self.setup()[chave]:
                it = QListWidgetItem(icone(nome), f"{nome}\n{info.get(nome, '')}"); it.setData(Qt.UserRole, nome)
                it.setToolTip(f"{info.get(nome, '')}\n(duplo clique remove)"); lw.addItem(it)

    # --- setups ---
    def recarregar(self, i=0):
        d = self.j.dados
        if not d["setups"]:
            d["setups"].append(novo_setup())
        ids = {r["id"] for r in d["estoque"]}
        for st in d["setups"]:  # relics de versões antigas entram na coleção
            for x in st["relics"]:
                if x.get("id") not in ids:
                    x.setdefault("id", uuid.uuid4().hex); x.setdefault("nome", "")
                    d["estoque"].append({k: x[k] for k in ("id", "nome", "base", "unica", "mods")}); ids.add(x["id"])
        self.combo.blockSignals(True); self.combo.clear()
        self.combo.addItems([st["nome"] for st in d["setups"]])
        self.combo.setCurrentIndex(i); self.combo.blockSignals(False)
        self.trocar()

    def trocar(self):
        self.sel = None
        self.listar(); self.mostrar_areas(); self.desenhar()

    def novo(self):
        self.j.dados["setups"].append(novo_setup(f'Setup {len(self.j.dados["setups"]) + 1}'))
        self.recarregar(len(self.j.dados["setups"]) - 1); self.salvar()

    def renomear(self):
        nome, ok = QInputDialog.getText(self, "Renomear", "Nome:", text=self.setup()["nome"])
        if ok and nome.strip():
            self.setup()["nome"] = nome.strip()
            self.recarregar(self.combo.currentIndex()); self.salvar()

    def excluir(self):
        if QMessageBox.question(self, "Excluir", "Excluir este setup?") == QMessageBox.Yes:
            del self.j.dados["setups"][self.combo.currentIndex()]
            self.recarregar(); self.salvar()

    def baixar(self):
        if getattr(self, "baixando", False):
            return
        self.baixando = True
        self.buffs.setText("Baixando imagens do poe2db, aguarde...")
        def tarefa():
            from .baixar import baixar_tudo
            try:
                self.baixado.emit(baixar_tudo())
            except Exception as e:
                self.baixado.emit(f"Falha: {e}")
        threading.Thread(target=tarefa, daemon=True).start()

    def fim_download(self, resultado):
        self.baixando = False
        self.listar(); self.mostrar_areas(); self.desenhar()
        QMessageBox.information(self, "Imagens", resultado)
