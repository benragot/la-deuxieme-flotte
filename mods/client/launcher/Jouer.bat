@echo off
rem Installe (la premiere fois) et lance le jeu sous Windows : double-cliquer sur ce fichier.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0jouer.ps1" %*
if errorlevel 1 pause
