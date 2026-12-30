"""Hotkeys globais pela API RegisterHotKey do Windows (funcionam com o jogo em foco)."""
import ctypes, sys, threading
from ctypes import wintypes
from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, QTimer, Signal

MODS = {"alt": 1, "ctrl": 2, "shift": 4, "win": 8}
TECLAS = {"space": 0x20, "tab": 0x09, "pause": 0x13, "insert": 0x2D, "delete": 0x2E, "home": 0x24,
          "end": 0x23, "page up": 0x21, "page down": 0x22, "scroll lock": 0x91,
          **{f"f{i}": 0x6F + i for i in range(1, 25)}, **{f"num {i}": 0x60 + i for i in range(10)},
          **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}}

def interpretar(combo):
    """'ctrl+f6' -> (modificadores, código da tecla)."""
    *mods, tecla = [p.strip() for p in combo.lower().split("+")]
    valor = 0
    for m in mods:
        valor |= MODS[m]
    return valor, TECLAS[tecla]

class _Filtro(QAbstractNativeEventFilter):
    def __init__(self):
        super().__init__()
        self.acoes, self.hwnd = {}, None

    def nativeEventFilter(self, tipo, mensagem):
        if bytes(tipo) == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(mensagem))
            if msg.message == 0x0312 and msg.wParam in self.acoes:  # WM_HOTKEY
                QTimer.singleShot(0, self.acoes[msg.wParam])
                return True, 0
        return False, 0

class _Gancho(QObject):
    """Gancho de teclado: captura só as teclas configuradas e não as repassa."""
    disparo = Signal(object)

    def __init__(self):
        super().__init__()
        self.acoes, self.presas, self.tid, self.thread = {}, set(), 0, None
        self.disparo.connect(lambda acao: acao())

    def iniciar(self, acoes):
        self.parar()
        self.acoes, self.presas = acoes, set()
        pronto = threading.Event()
        self.ok = False
        self.thread = threading.Thread(target=self._rodar, args=(pronto,), daemon=True)
        self.thread.start()
        pronto.wait(2)
        return self.ok

    def parar(self):
        if self.thread and self.thread.is_alive():
            ctypes.windll.user32.PostThreadMessageW(self.tid, 0x12, 0, 0)  # WM_QUIT
            self.thread.join(1)
        self.thread = None

    def _rodar(self, pronto):
        user = ctypes.WinDLL("user32", use_last_error=True)
        kernel = ctypes.WinDLL("kernel32")
        LRESULT = wintypes.LPARAM
        PROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user.CallNextHookEx.restype = LRESULT
        user.SetWindowsHookExW.argtypes = [ctypes.c_int, PROC, wintypes.HINSTANCE, wintypes.DWORD]
        user.SetWindowsHookExW.restype = wintypes.HHOOK
        user.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
        kernel.GetModuleHandleW.restype = wintypes.HMODULE

        def apertada(vk):
            return bool(user.GetAsyncKeyState(vk) & 0x8000)

        def proc(codigo, evento, dados):
            if codigo == 0:
                info = ctypes.cast(dados, ctypes.POINTER(wintypes.DWORD))
                vk, flags = info[0], info[2]
                if not flags & 0x10:  # ignora o que o próprio app (ou outro) digita
                    if evento in (0x101, 0x105) and vk in self.presas:  # soltou
                        self.presas.discard(vk)
                        return 1
                    if evento in (0x100, 0x104):  # apertou
                        if vk in self.presas:
                            return 1
                        mods = (apertada(0x12) * 1 | apertada(0x11) * 2 | apertada(0x10) * 4
                                | (apertada(0x5B) or apertada(0x5C)) * 8)
                        if acao := self.acoes.get((mods, vk)):
                            self.presas.add(vk)
                            self.disparo.emit(acao)
                            return 1
            return user.CallNextHookEx(None, codigo, evento, dados)

        funcao = PROC(proc)
        self.tid = kernel.GetCurrentThreadId()
        msg = wintypes.MSG()
        user.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # cria a fila de mensagens
        gancho = user.SetWindowsHookExW(13, funcao, kernel.GetModuleHandleW(None), 0)
        self.ok = bool(gancho)
        pronto.set()
        if gancho:
            while user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
            user.UnhookWindowsHookEx(gancho)

_filtro = None
_gancho = None

def registrar(hwnd, dados, ao_macro, ao_pausar, ao_parar):
    """Recria todas as hotkeys. Retorna lista de problemas."""
    global _filtro, _gancho
    if sys.platform != "win32":
        return ["Hotkeys globais só funcionam no Windows."]
    api = ctypes.WinDLL("user32", use_last_error=True)
    if _filtro is None:
        _filtro = _Filtro()
        QCoreApplication.instance().installNativeEventFilter(_filtro)
        _gancho = _Gancho()
    _gancho.parar()
    for ident in _filtro.acoes:
        api.UnregisterHotKey(wintypes.HWND(_filtro.hwnd), ident)
    _filtro.acoes, _filtro.hwnd = {}, hwnd
    cfg, usadas, erros = dados["config"], {}, []
    prioridade, capturadas = cfg["prioridade"], {}
    itens = [(cfg["emergencia"], "Emergência", ao_parar), (cfg["pausa"], "Pausar", ao_pausar)]
    itens += [(m["hotkey"], m["nome"], lambda i=m["id"]: ao_macro(i)) for m in dados["macros"] + dados["mouse"] if m["ativo"]]
    for ident, (combo, nome, acao) in enumerate(itens, 1):
        if not combo.strip():
            continue
        try:
            chave = interpretar(combo)
        except KeyError:
            erros.append(f"Hotkey inválida em {nome}: '{combo}'")
            continue
        if chave in usadas:
            erros.append(f"Hotkey duplicada '{combo}': {usadas[chave]} e {nome}")
        elif prioridade:
            usadas[chave] = nome
            capturadas[chave] = acao
        elif api.RegisterHotKey(wintypes.HWND(hwnd), ident, chave[0] | 0x4000, chave[1]):
            usadas[chave] = nome
            _filtro.acoes[ident] = acao
        else:
            erros.append(f"'{combo}' ({nome}) já está em uso por outro programa. Escolha outra ou ligue a prioridade em Configurações.")
    if capturadas and not _gancho.iniciar(capturadas):
        erros.append("Não consegui ativar a prioridade das hotkeys.")
    return erros
