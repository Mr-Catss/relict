@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
chcp 65001 >nul
title RELICT Stop

set "PYTHON=%~dp0.venv\Scripts\python.exe"
set "STOPFLAG=%~dp0logs\stop.flag"

if not exist "%~dp0logs" mkdir "%~dp0logs" >nul 2>&1

rem Сигнал циклу перезапуска в start_bot.bat: он увидит флаг и не перезапустит бота.
echo stop > "%STOPFLAG%"

rem Ищем только python.exe из этого .venv с аргументом -m relict.
rem Путь берём абсолютным от папки bat-файла, поэтому чужие Python-программы не трогаются.
set "RELICT_PYTHON=%PYTHON%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$py=$env:RELICT_PYTHON; $re='(?i)'+[regex]::Escape($py); $found=@(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -and ($_.CommandLine -replace '/','\') -match $re -and $_.CommandLine -match '(^|\s)-m\s+relict(\s|$)' }); if ($found.Count -eq 0) { Write-Host 'Боты, запущенные из этой папки, не найдены.' } else { foreach ($p in $found) { Write-Host ('Остановка PID ' + $p.ProcessId); Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue } }"

echo.
echo Флаг остановки выставлен: %STOPFLAG%
echo Ищем только процессы python.exe с путём %PYTHON% и аргументом -m relict.
echo Если бот запущен иначе (вручную, с активацией окружения или из другой копии проекта),
echo надёжно отличить его нельзя: закрой его окно или заверши процесс в Диспетчере задач.
echo Другие Python-программы не трогаются.
echo.
pause
exit /b 0
