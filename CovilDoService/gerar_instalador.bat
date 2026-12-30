@echo off
cd /d "%~dp0"
call gerar_exe.bat
if not exist "dist\Covil do Service.exe" goto erro
for /f %%v in ('.venv\Scripts\python -c "from app.versao import VERSAO;print(VERSAO)"') do set VER=%%v
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% (echo Instale o Inno Setup 6 em jrsoftware.org/isinfo.php & goto erro)
%ISCC% /DVersao=%VER% instalador.iss || goto erro
echo.
echo Pronto: saida\CovilDoService-Setup.exe
pause
exit /b 0
:erro
echo Falhou.
pause
