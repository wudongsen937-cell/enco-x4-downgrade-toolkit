@echo off
chcp 65001 >nul
cd /d "%~dp0.."

if not exist "tools\adb.exe" (
    echo [错误] 未找到 tools\adb.exe
    pause
    exit /b 1
)

echo ============================================================
echo  耳机固件版本检查
echo ============================================================
echo.
echo 正在读取最近日志中的版本信息...
echo.

tools\adb.exe logcat -d -v time | findstr /i "MSG_RECEIVE_REMOTE_VERSION"

echo.
echo 如果看到 "left version = 112, right version =112" 即为 V112。
echo 如果暂时看不到，请确认耳机已重新连接后再次运行本脚本。
echo.
pause
