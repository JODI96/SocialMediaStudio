@echo off
chcp 65001 >nul
title Lernstudio
cd /d "%~dp0"
node studio/server.mjs --oeffnen
pause
