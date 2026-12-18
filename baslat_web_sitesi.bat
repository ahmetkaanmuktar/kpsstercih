@echo off
chcp 65001 >nul
title KPSS 2026/2 Tercih Robotu - Web Sunucusu
cd /d "%~dp0tercih-rehberi"
echo ============================================================
echo KPSS 2026/2 Evrensel On Lisans Tercih Robotu Baslatiliyor...
echo Tarayicida http://localhost:8080 aciliyor...
echo ============================================================
start "" "http://localhost:8080"
python -m http.server 8080
pause
