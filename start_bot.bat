@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
chcp 65001 >nul
title RELICT Bot

rem Абсолютные пути от папки самого bat-файла: скрипт работает из любой папки.
set "PYTHON=%~dp0.venv\Scripts\python.exe"
set "ENVFILE=%~dp0.env"
set "LOGDIR=%~dp0logs"
set "LOGFILE=%~dp0logs\bot.log"
set "STOPFLAG=%~dp0logs\stop.flag"

if not exist "%PYTHON%" (
    echo Не найдено виртуальное окружение. Создай его командой python -m venv .venv и установи зависимости: pip install -e .
    echo.
    pause
    exit /b 1
)

if not exist "%ENVFILE%" (
    echo Не найден .env, скопируй .env.example в .env и впиши токен
    echo.
    pause
    exit /b 1
)

if not exist "%LOGDIR%" mkdir "%LOGDIR%" >nul 2>&1
if errorlevel 1 (
    echo Не удалось создать папку logs. Проверь права на запись в папку проекта.
    echo.
    pause
    exit /b 1
)

if exist "%STOPFLAG%" del "%STOPFLAG%" >nul 2>&1

echo [%DATE% %TIME%] === Запуск RELICT === >> "%LOGFILE%"

set "FAILS=0"
set "WINDOW_START=0"

:loop
if exist "%STOPFLAG%" goto stopped

echo [%DATE% %TIME%] Запуск бота... >> "%LOGFILE%"

rem Прямой запуск из .venv без активации. PowerShell здесь только дублирует вывод в лог.
rem Коды завершения по Ctrl+C (0xC000013A / 0xC0000139) приводятся к 0, чтобы cmd
rem не показывал "Terminate batch job?" и не ловил прерывание как падение.
set "RELICT_PYTHON=%PYTHON%"
set "RELICT_LOGFILE=%LOGFILE%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8; $fs=[IO.File]::Open($env:RELICT_LOGFILE,[IO.FileMode]::Append,[IO.FileAccess]::Write,[IO.FileShare]::ReadWrite); $w=[IO.StreamWriter]::new($fs,[Text.Encoding]::UTF8); try { & $env:RELICT_PYTHON -m relict 2>&1 | ForEach-Object { $line = if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.ToString() } else { [string]$_ }; $w.WriteLine($line); $line } } finally { $w.Dispose() }; $rc=$LASTEXITCODE; if ($rc -eq -1073741510 -or $rc -eq 3221225786 -or $rc -eq -1073741511 -or $rc -eq 3221225785) { $rc=0 }; exit $rc"
set "RC=%ERRORLEVEL%"

rem Команда остановки важнее кода завершения: бот мог быть убит stop_bot.bat.
if exist "%STOPFLAG%" goto stopped

rem Нормальный выход и Ctrl+C перезапуска не требуют.
if "%RC%"=="0" goto normal_stop
if "%RC%"=="130" goto normal_stop

for /f %%i in ('powershell -NoProfile -Command "[int][DateTime]::Now.TimeOfDay.TotalSeconds"') do set "NOW=%%i"

if !FAILS! EQU 0 (
    set "WINDOW_START=!NOW!"
    set /a FAILS=1
) else (
    set /a ELAPSED=!NOW!-!WINDOW_START!
    if !ELAPSED! LSS 0 set /a ELAPSED+=86400
    if !ELAPSED! GEQ 60 (
        set "WINDOW_START=!NOW!"
        set /a FAILS=1
    ) else (
        set /a FAILS+=1
    )
)

echo [%DATE% %TIME%] Бот завершился с кодом !RC! (падений за минуту: !FAILS!) >> "%LOGFILE%"

if !FAILS! GEQ 5 (
    echo.
    echo Бот упал 5 раз менее чем за минуту. Остановка, чтобы не зацикливаться.
    echo Подробности в файле %LOGFILE%
    echo [%DATE% %TIME%] Остановка: 5 падений за минуту >> "%LOGFILE%"
    goto stopped
)

echo.
echo Бот завершился с ошибкой (код !RC!). Повтор через 5 секунд...
ping -n 6 127.0.0.1 >nul
if exist "%STOPFLAG%" goto stopped
goto loop

:normal_stop
echo.
echo Бот завершился нормально (код 0). Перезапуск не требуется.
echo [%DATE% %TIME%] Нормальная остановка >> "%LOGFILE%"
goto stopped

:stopped
echo.
if exist "%STOPFLAG%" (
    echo Причина: получена команда остановки из stop_bot.bat.
    echo [%DATE% %TIME%] Остановка: команда из stop_bot.bat >> "%LOGFILE%"
    del "%STOPFLAG%" >nul 2>&1
)
echo Лог: %LOGFILE%
echo Окно не закроется само. Нажми любую клавишу для выхода.
pause
exit /b 0
