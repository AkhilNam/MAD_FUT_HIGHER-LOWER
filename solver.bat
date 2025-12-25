@echo off
set imagePath=%1

if "%~1"=="" (
    echo No image provided.
    set /p imagePath="Please enter the path to the screenshot (or drag it here): "
)

REM Remove potential quotes from the variable
set imagePath=%imagePath:"=%

if "%imagePath%"=="" (
    echo No path entered. Exiting.
    pause
    exit /b
)

echo Running Madfut Solver on: "%imagePath%"
python "%~dp0src\main.py" "%imagePath%" --data "%~dp0data\stats.csv"

echo.
pause
