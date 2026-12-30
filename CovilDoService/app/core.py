"""Lógica pura: modelos, variáveis e sequência de envios."""
import random, re, uuid

TRADE, REPETIR = "Anúncio de trade", "Mensagem/comando repetido"
CONFIG = {"emergencia": "f12", "pausa": "f11", "escuro": True, "prioridade": False}

def novo_macro(tipo=TRADE):
    return {"id": uuid.uuid4().hex, "nome": "Service - Trade" if tipo == TRADE else "Repetir",
            "tipo": tipo, "ativo": True, "hotkey": "",
            "canais": "1\n2\n3\n4\n5", "comando": "/trade {canal}", "prefixo": "$",
            "mensagem": "", "intervalo": 10.0, "espera_ms": 500, "repetir_troca": 1, "repetir_msg": 1, "entre_msg_ms": 2000, "chat_ms": 200, "antes_enviar_ms": 200, "abrir": "enter",
            "enviar": "enter", "ciclos": 0, "aleatorio": False, "atraso": 3.0, "colar": True}

def canais_reps(m):
    """Um canal por linha; # desativa; '3*2' repete o /trade do canal 3 duas vezes."""
    saida = []
    for linha in m["canais"].splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        achou = re.fullmatch(r"(.+?)\s*\*\s*(\d+)", linha)
        saida.append((achou.group(1), int(achou.group(2))) if achou else (linha, m["repetir_troca"]))
    return saida

def canais_ativos(m):
    return [c for c, _ in canais_reps(m)]

def substituir(texto, canal="", contador=1):
    return texto.replace("{canal}", str(canal)).replace("{contador}", str(contador))

def validar(m):
    if not m["mensagem"].strip():
        return "A mensagem/comando está vazio."
    if m["tipo"] == TRADE:
        if not m["comando"].strip():
            return "O comando de troca de canal está vazio."
        if not canais_ativos(m):
            return "Nenhum canal ativo."
    if not m["enviar"].strip():
        return "Defina a tecla de enviar."
    return ""

def _linha(m, texto):
    abrir = [("tecla", m["abrir"])] if m["abrir"].strip() else []
    if abrir:
        abrir.append(("esperar", m["chat_ms"] / 1000))
    return abrir + [("texto", texto), ("esperar", m["antes_enviar_ms"] / 1000), ("tecla", m["enviar"])]

def envios(m, um_so=False):
    """Gera (canal, texto enviado, ações). ciclos = 0 repete até parar."""
    ciclo = contador = 0
    while m["ciclos"] == 0 or ciclo < m["ciclos"]:
        canais = canais_reps(m) if m["tipo"] == TRADE else [("", 1)]
        if m["aleatorio"]:
            random.shuffle(canais)
        for canal, vezes in canais:
            contador += 1
            msg = substituir(m["mensagem"], canal, contador).replace("\n", " ")
            acoes = []
            if m["tipo"] == TRADE:
                msg = f'{m["prefixo"]} {msg}'.strip()
                for _ in range(max(1, vezes)):
                    acoes += _linha(m, substituir(m["comando"], canal, contador))
                    acoes.append(("esperar", m["espera_ms"] / 1000))
            for i in range(max(1, m["repetir_msg"]) if m["tipo"] == TRADE else 1):
                if i:
                    acoes.append(("esperar", m["entre_msg_ms"] / 1000))
                acoes += _linha(m, msg)
            yield canal, msg, acoes
            if um_so:
                return
        ciclo += 1

def previa(m):
    if erro := validar(m):
        return erro
    partes = []
    for canal, msg, _ in envios({**m, "ciclos": 1, "aleatorio": False}):
        if m["tipo"] == TRADE:
            partes.append(substituir(m["comando"], canal) + f' (x{max(1, m["repetir_troca"])})')
            msg += f' (x{max(1, m["repetir_msg"])})'
        partes += [msg, f'espera {m["intervalo"]:g}s']
    return " → ".join(partes) + (" (ordem aleatória)" if m["aleatorio"] else "")
