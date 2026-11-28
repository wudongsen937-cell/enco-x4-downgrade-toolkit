@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0.."

echo ============================================================
echo  OPPO Enco X4 降级工具 - 一键准备
echo ============================================================
echo.

REM ---------- 1. 检查 Python ----------
set "PY=python"
where python >nul 2>&1
if errorlevel 1 (
    set "PY=py -3"
    where py >nul 2>&1
    if errorlevel 1 (
        echo [错误] 未找到 Python。请先安装 Python 3.9+ 并勾选 Add Python to PATH。
        pause
        exit /b 1
    )
)
echo [1/6] Python 可用: %PY%

REM ---------- 2. 检查 adb ----------
if not exist "tools\adb.exe" (
    echo [错误] 未找到 tools\adb.exe。
    pause
    exit /b 1
)

set "ADB=tools\adb.exe"
%ADB% devices | findstr /r /c:"^[0-9A-Za-z]*[-._:]*[0-9A-Za-z]*\tdevice" >nul
if errorlevel 1 (
    echo [错误] 未检测到 adb 设备。请确认：
    echo   1) 手机已开启 USB 调试
    echo   2) 数据线可传输数据
    echo   3) 手机上已允许 USB 调试授权
    %ADB% devices
    pause
    exit /b 1
)
echo [2/6] adb 设备已连接

REM ---------- 3. 获取电脑 IP 并写入手机 ----------
echo [3/6] 获取电脑局域网 IP...
%PY% -c "import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.connect(('8.8.8.8',80));print(s.getsockname()[0]);s.close()" > x4_host.txt
set /p HOST_IP=<x4_host.txt
if "%HOST_IP%"=="" (
    echo [错误] 无法获取电脑 IP，请手动创建 x4_host.txt 并写入电脑 IP。
    pause
    exit /b 1
)
echo       电脑 IP = %HOST_IP%
%ADB% push x4_host.txt /data/local/tmp/x4_host.txt >nul
%ADB% shell chmod 644 /data/local/tmp/x4_host.txt >nul 2>&1

REM ---------- 4. 安装应用与白名单 ----------
echo [4/6] 安装补丁版欢律与白名单...
%ADB% uninstall com.heytap.headset >nul 2>&1
%ADB% install heymelody_downgrade.apk >nul
if errorlevel 1 (
    echo [错误] APK 安装失败。
    pause
    exit /b 1
)
%ADB% push whitelist.json /data/local/tmp/whitelist.json >nul
%ADB% shell chmod 644 /data/local/tmp/whitelist.json >nul 2>&1

REM ---------- 5. 设置手机代理 ----------
echo [5/6] 设置手机 Wi-Fi 代理为 %HOST_IP%:8090 ...
%ADB% shell settings put global http_proxy %HOST_IP%:8090

REM ---------- 6. 启动代理 ----------
echo [6/6] 启动本地代理...
start "X4 Proxy" /min cmd /c "chcp 65001 >nul && %PY% x4_downgrade_proxy.py 112"
timeout /t 3 >nul

echo.
echo ============================================================
echo  准备完成！
echo.
echo  下一步：
echo   1) 打开手机上的欢律，等待「发现新版本 999.999.100」弹窗
echo   2) 点「更新」 -^> 「确定」
echo   3) 双耳放在充电盒内并保持开盖，等待约 3 分钟
echo   4) 成功后运行 scripts\check_version.bat 验证版本
echo   5) 最后运行 scripts\restore.bat 恢复手机代理
echo.
echo  注意：标题为 X4 Proxy 的窗口请保持打开，直到升级完成。
echo ============================================================
pause
