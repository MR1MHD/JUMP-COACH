@echo off
REM ============================================================================
REM Test Runner for JumpCoach-ML
REM ============================================================================
REM 
REM This script runs various tests for the JumpCoach-ML project
REM
REM Usage:
REM   run_tests.bat all           - Run all tests
REM   run_tests.bat angles        - Run angles tests only  
REM   run_tests.bat poses         - Run mediapipe_pose tests only
REM   run_tests.bat cleaning      - Run pose_cleaning tests only
REM   run_tests.bat help          - Show this help
REM
REM ============================================================================

setlocal enabledelayedexpansion

set VENV=.\.venv\Scripts\python.exe
set TEST_DIR=tests

if not exist %VENV% (
    echo Error: Virtual environment not found at %VENV%
    echo Please run: python -m venv .venv
    exit /b 1
)

if "%1"=="" (
    echo Running ALL tests...
    %VENV% %TEST_DIR%\test_angles_calculation.py
    goto :end
)

if "%1"=="all" (
    echo Running ALL tests...
    %VENV% %TEST_DIR%\test_angles_calculation.py
    goto :end
)

if "%1"=="angles" (
    echo Running ANGLES tests...
    %VENV% %TEST_DIR%\test_angles_calculation.py
    goto :end
)

if "%1"=="poses" (
    echo Running MEDIAPIPE_POSE tests...
    %VENV% %TEST_DIR%\test_mediapipe_pose.py
    goto :end
)

if "%1"=="cleaning" (
    echo Running POSE_CLEANING tests...
    %VENV% %TEST_DIR%\test_pose_cleaning.py
    goto :end
)

if "%1"=="pytest" (
    echo Running tests with pytest...
    %VENV% -m pytest tests/ -v
    goto :end
)

if "%1"=="help" (
    echo ============================================================
    echo JumpCoach-ML Test Runner
    echo ============================================================
    echo.
    echo Usage:
    echo   run_tests.bat [command]
    echo.
    echo Commands:
    echo   all          - Run all tests (default)
    echo   angles       - Test angles.py only
    echo   poses        - Test mediapipe_pose.py only  
    echo   cleaning     - Test pose_cleaning.py only
    echo   pytest [args] - Run with pytest (e.g., "pytest angles -v")
    echo   help         - Show this help message
    echo.
    echo Examples:
    echo   run_tests.bat
    echo   run_tests.bat all
    echo   run_tests.bat angles
    echo   run_tests.bat pytest angles -v -s
    echo.
    goto :end
)

echo Unknown command: %1
echo Try: run_tests.bat help
exit /b 1

:end
pause
