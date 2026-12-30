"""Auto clique: repete um botão do mouse na posição atual do cursor."""
import ctypes, random, sys, threading, time, uuid

# botão: (evento ao apertar, evento ao soltar, dado extra)
BOTOES = {"esquerdo": (0x2, 0x4, 0), "direito": (0x8, 0x10, 0), "meio": (0x20, 0x40, 0),
          "voltar": (0x80, 0x100, 1), "avancar": (0x80, 0x100, 2)}
NOMES = {"esquerdo": "Botão esquerdo", "direito": "Botão direito", "meio": "Botão do meio (scroll)",
         "voltar": "Lateral: voltar", "avancar": "Lateral: avançar"}

def novo_mouse():
    return {"id": uuid.uuid4().hex, "nome": "Auto clique", "ativo": True, "hotkey": "", "botao": "esquerdo",
            "intervalo_ms": 100, "variacao_ms": 0, "cliques": 0, "atraso": 3.0}

def clicar(botao):
    baixo, cima, dado = BOTOES[botao]
    api = ctypes.windll.user32
    api.mouse_event(baixo, 0, 0, dado, 0)
    time.sleep(0.012)
    api.mouse_event(cima, 0, 0, dado, 0)

class Clicador:
    def __init__(self):
        self.thread, self.parado, self.ident, self.total, self.nome = None, threading.Event(), None, 0, ""

    def rodando(self):
        return bool(self.thread and self.thread.is_alive())

    def alternar(self, m):
        return self.parar() if self.rodando() and self.ident == m["id"] else self.iniciar(m)

    def iniciar(self, m):
        if sys.platform != "win32":
            return "O auto clique só funciona no Windows."
        self.parar()
        if m["botao"] not in BOTOES:
            return "Botão inválido."
        self.parado, self.ident, self.total, self.nome = threading.Event(), m["id"], 0, m["nome"]
        self.thread = threading.Thread(target=self._rodar, args=(dict(m), self.parado), daemon=True)
        self.thread.start()
        return ""

    def parar(self):
        self.parado.set()
        return ""

    def _rodar(self, m, parado):
        if parado.wait(m["atraso"]):
            return
        while not parado.is_set():
            clicar(m["botao"])
            self.total += 1
            if m["cliques"] and self.total >= m["cliques"]:
                break
            espera = m["intervalo_ms"] + random.uniform(-m["variacao_ms"], m["variacao_ms"])
            parado.wait(max(20, espera) / 1000)

    def status(self):
        return f"{self.nome}: clicando · {self.total} cliques" if self.rodando() and not self.parado.is_set() else ""
