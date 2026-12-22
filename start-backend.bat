@echo off
chcp 65001 >nul
title 后端服务 - 智能日程管理系统
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] 未找到虚拟环境，请先执行：py -3.12 -m venv .venv
    pause
    exit /b 1
)
echo 正在启动后端：http://127.0.0.1:8000/docs
".venv\Scripts\python.exe" run.py
pause
