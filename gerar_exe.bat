@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto erro
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || goto erro
.venv\Scripts\python -m PyInstaller --noconfirm --noconsole --onefile --add-data "icones;icones" --add-data "assets;assets" --icon assets\icone.ico --uac-admin --name "Covil do Service" main.py || goto erro
echo.
echo Pronto: dist\Covil do Service.exe
pause
exit /b 0
:erro
echo.
echo Falhou. Copie a mensagem de erro acima.
pause
