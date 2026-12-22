@echo off
chcp 65001 >nul
title 前端服务 - 智能日程管理系统
set "PATH=D:\nodejs;%PATH%"
cd /d "%~dp0frontend"
if not exist "node_modules" (
    echo 首次运行，正在安装依赖...
    call npm install --no-fund --no-audit
)
echo 正在启动前端：http://127.0.0.1:5173
call npm run dev
pause
