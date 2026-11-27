@echo off
setlocal
cd /d "%~dp0"

py -m pip install --upgrade keyring playwright pyinstaller pillow
if errorlevel 1 python -m pip install --upgrade keyring playwright pyinstaller pillow
if errorlevel 1 goto :erreur

python -m playwright install chromium
if errorlevel 1 goto :erreur

pyinstaller --onefile --noconsole --name ClientOpenCode ^
  --add-data "bootstrap_colab.py;." ^
  --add-data "demarrer_colab.py;." ^
  --hidden-import keyring.backends.Windows ^
  client.py
if errorlevel 1 goto :erreur

echo.
echo Termine : dist\ClientOpenCode.exe
echo Copie ce exe sur ton PC, puis double-clique-dessus.
goto :eof

:erreur
echo ECHEC de la construction. Lire la sortie ci-dessus.
exit /b 1
