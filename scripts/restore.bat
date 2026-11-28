@echo off
chcp 65001 >nul
cd /d "%~dp0.."

echo ============================================================
echo  恢复环境
echo ============================================================

if exist "tools\adb.exe" (
    tools\adb.exe shell settings put global http_proxy :0
    echo [OK] 手机代理已清除（:0）
) else (
    echo [提示] 未找到 adb，请手动执行：adb shell settings put global http_proxy :0
)

echo.
echo 请手动关闭标题为 "X4 Proxy" 的黑色代理窗口。
echo 如想恢复官方欢律，请卸载补丁版后从应用商店重新安装。
echo.
pause
