@echo off
chcp 65001 >nul
title 后端服务 - 智能日程管理系统
cd /d "%~dp0backend"

netstat -ano | find ":8000" | find "LISTENING" >nul
if not errorlevel 1 goto already

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] 未找到虚拟环境，请先执行：py -3.12 -m venv .venv
    pause
    exit /b 1
)

echo 正在启动后端：http://127.0.0.1:8000/docs
".venv\Scripts\python.exe" run.py
pause
exit /b 0

:already
echo 检测到 8000 端口已有服务在运行，不再重复启动，直接打开接口文档...
start "" http://127.0.0.1:8000/docs
ping -n 3 127.0.0.1 >nul
exit /b 0
