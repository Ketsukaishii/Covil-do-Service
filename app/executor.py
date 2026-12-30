import threading, time
from . import core, digitacao

class Executor:
    def __init__(self):
        self.thread = None
        self.parado = threading.Event()
        self.pausado = False
        self.macro_id = None
        self.status = "Parado"
        self.log = []
        self.trava = threading.Lock()  # um texto por vez no chat

    def rodando(self):
        return bool(self.thread and self.thread.is_alive())

    def iniciar(self, macro, um_so=False):
        rapido = macro["tipo"] == core.REPETIR and macro["ciclos"] == 1
        if rapido and not um_so:
            if erro := core.validar(macro):
                return erro
            threading.Thread(target=self._rapido, args=(dict(macro),), daemon=True).start()
            return ""
        if self.rodando():
            return "Já existe um macro rodando. Pare-o primeiro."
        if erro := core.validar(macro):
            return erro
        self.parado, self.pausado, self.macro_id = threading.Event(), False, macro["id"]
        self.thread = threading.Thread(target=self._rodar, args=(dict(macro), um_so, self.parado), daemon=True)
        self.thread.start()
        return ""

    def _rapido(self, m):
        time.sleep(m["atraso"])
        if not self.trava.acquire(timeout=15):
            return self.log.append(f'{m["nome"]}: chat ocupado, tente de novo.')
        try:
            for _, msg, acoes in core.envios(m):
                for tipo, valor in acoes:
                    if tipo == "tecla":
                        digitacao.tecla(valor)
                    elif tipo == "texto":
                        digitacao.texto(valor, m["colar"])
                    else:
                        time.sleep(valor)
                self.log.append(f'{time.strftime("%H:%M:%S")} · {m["nome"]} · {msg}')
        except Exception as erro:
            self.log.append(f"ERRO: {erro}")
        finally:
            self.trava.release()

    def parar(self):
        self.parado.set()

    def pausar(self):
        if self.rodando():
            self.pausado = not self.pausado

    def _esperar(self, segundos, parado, rotulo=""):
        """Espera congelando durante a pausa. False = parar."""
        fim_restante, ultimo = segundos, time.monotonic()
        while not parado.is_set():
            agora = time.monotonic()
            if not self.pausado:
                fim_restante -= agora - ultimo
            ultimo = agora
            if rotulo:
                self.status = f'{"PAUSADO · " if self.pausado else ""}{rotulo} {max(fim_restante, 0):.1f}s'
            if fim_restante <= 0 and not self.pausado:
                return True
            parado.wait(0.05)
        return False

    def _rodar(self, m, um_so, parado):
        try:
            if not self._esperar(m["atraso"], parado, f'{m["nome"]}: começa em'):
                return
            enviados = 0
            for canal, msg, acoes in core.envios(m, um_so):
                if enviados and not self._esperar(max(m["intervalo"], 0.5), parado,
                        f'{m["nome"]} · enviados: {enviados} · próximo ({canal or "-"}) em'):
                    return
                self.status = f'{m["nome"]} · canal {canal or "-"} · enviando'
                with self.trava:
                    for tipo, valor in acoes:
                        if not self._esperar(valor if tipo == "esperar" else 0, parado):
                            return
                        if tipo == "tecla":
                            digitacao.tecla(valor)
                        elif tipo == "texto":
                            digitacao.texto(valor, m["colar"])
                enviados += 1
                self.log.append(f'{time.strftime("%H:%M:%S")} · canal {canal or "-"} · {msg}')
        except Exception as e:
            self.log.append(f"ERRO: {e}")
        finally:
            self.status = "Parado"
