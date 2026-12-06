@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo   ============================================
echo    Wallpaper Planet / 壁纸星球
echo    Local static server
echo    Open: http://localhost:8000
echo    Stop: press Ctrl+C
echo   ============================================
echo.
python -m http.server 8000
pause
