# Covil do Service

## Instalar e rodar (Windows, Python 3.11+)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python main.py

## Testes
    pip install pytest
    python -m pytest

## Gerar o .exe
    pip install pyinstaller
    pyinstaller --noconsole --onefile --name "Covil do Service" --uac-admin main.py
O arquivo sai em `dist\Covil do Service.exe`. `--uac-admin` faz ele pedir administrador.

## Uso
- Macros: crie um trade ou um repetido; tudo salva sozinho em `%APPDATA%\PoEMacros\dados.json`.
- Canais: um por linha. A ordem das linhas é a ordem de envio; `#` na frente desativa.
- A hotkey do macro inicia e, apertada de novo, para. F11 pausa, F12 para tudo.
- Prefira teclas F como hotkey; letras soltas disparam enquanto você digita.
- Configurações: hotkeys globais, tema e backup.

## Como testar cada etapa
1. Janela e lista: crie, duplique, desative e exclua macros.
2. Salvamento: edite, feche, reabra e confira.
3. Prévia e 1 canal: escreva a mensagem, clique em "Testar 1 canal" e, nos 3s, clique no Bloco de Notas.
4. Execução: no Bloco de Notas, inicie pela hotkey; teste F11 e F12. Depois teste no jogo.
5. Repetido: mensagem `teste {contador}`, 3 repetições.
