@echo off
chcp 65001 >nul
title KPSS 2026/2 Telegram Tercih Botu
cd /d "%~dp0"
python "%~dp0telegram_bot\bot.py"
pause
