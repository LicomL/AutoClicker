@echo off
title AutoClicker Pro - Compilador
color 0A

echo.
echo  ==========================================
echo   AutoClicker Pro - Instalacao e Compilacao
echo  ==========================================
echo.

echo [1/3] Instalando dependencias Python...
pip install pyautogui keyboard pynput pyinstaller
echo.

echo [2/3] Compilando para .exe (aguarde)...
pyinstaller --onefile --windowed --name "AutoClickerPro" --icon=NONE autoclicker.py
echo.

echo [3/3] Concluido!
echo.
echo  O arquivo AutoClickerPro.exe esta na pasta: dist\
echo.
pause
