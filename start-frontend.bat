@echo off
chcp 65001 >nul
title 前端服务 - 智能日程管理系统
set "PATH=D:\nodejs;%PATH%"
cd /d "%~dp0frontend"

netstat -ano | find ":5173" | find "LISTENING" >nul
if not errorlevel 1 goto already

if not exist "node_modules" (
    echo 首次运行，正在安装依赖...
    call npm install --no-fund --no-audit
)

echo 正在启动前端：http://127.0.0.1:5173
start "" cmd /c "ping -n 7 127.0.0.1 >nul & start http://127.0.0.1:5173"
call npm run dev
pause
exit /b 0

:already
echo 检测到前端服务已在运行，直接打开浏览器...
start "" http://127.0.0.1:5173
ping -n 3 127.0.0.1 >nul
exit /b 0
