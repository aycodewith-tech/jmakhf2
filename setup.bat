@echo off
REM ===================================================================
REM  JMAK HF - one-command setup for Windows
REM
REM  What it does, in order:
REM    1. finds a Python 3.9 or newer interpreter
REM    2. creates .venv  (re-uses it when it already works)
REM    3. installs pywebview, requests, psutil and huggingface_hub
REM    4. installs the inference engine: a prebuilt wheel when one
REM       exists for this platform, a source build when one does not
REM    5. runs the app's own environment check and reports the result
REM
REM  Usage (double-click works too):
REM    setup.bat              install, or repair an existing install
REM    setup.bat --check      report only, change nothing
REM    setup.bat --rebuild    throw away .venv and install from scratch
REM    setup.bat --no-engine  install everything except llama-cpp-python
REM    setup.bat --no-pause   do not wait for a key at the end
REM    setup.bat --help
REM
REM  macOS and Linux users: run setup.sh instead.
REM ===================================================================
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "ROOT=%CD%"
set "VENV=%ROOT%\.venv"
set "VENV_PY=%VENV%\Scripts\python.exe"
set "WHEEL_INDEX=https://abetlen.github.io/llama-cpp-python/whl/cpu"
set "MODE=install"
set "WITH_ENGINE=1"
set "REBUILD=0"
set "NOPAUSE=0"
set "CORE_OK=0"
set "ENGINE_OK=0"
set "RC=0"

:parse
if "%~1"=="" goto parsed
if /i "%~1"=="--check"     set "MODE=check"
if /i "%~1"=="--dry-run"   set "MODE=check"
if /i "%~1"=="--rebuild"   set "REBUILD=1"
if /i "%~1"=="--no-engine" set "WITH_ENGINE=0"
if /i "%~1"=="--no-pause"  set "NOPAUSE=1"
if /i "%~1"=="--help"      goto usage
if /i "%~1"=="-h"          goto usage
shift
if not "%~1"=="" goto parse

:parsed
echo.
echo JMAK HF - setup
echo ------------------------------------------------------------
echo        project folder : %ROOT%
echo.

REM ------------------------------------------------ 1. find python
set "PY="
set "PYVER=?"
where py >nul 2>&1
if not errorlevel 1 (
  for %%V in (3.11 3.12 3.10 3.9 3.13 3.14) do (
    py -%%V -c "import sys" >nul 2>&1
    if not errorlevel 1 if not defined PY set "PY=py -%%V"
  )
)
if not defined PY (
  where python >nul 2>&1
  if not errorlevel 1 set "PY=python"
)

echo ^> Python
if not defined PY goto no_python
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
if errorlevel 1 goto no_python
for /f "delims=" %%V in ('%PY% -c "import sys;print(sys.version.split()[0])"') do set "PYVER=%%V"
echo   [ok] found Python %PYVER%  (%PY%)

REM ------------------------------------------------ 2. the venv
set "VENV_OK=0"
if exist "%VENV_PY%" (
  "%VENV_PY%" -c "import sys" >nul 2>&1
  if not errorlevel 1 set "VENV_OK=1"
)

if "%REBUILD%"=="1" if exist "%VENV%" rmdir /s /q "%VENV%"
if "%REBUILD%"=="1" set "VENV_OK=0"

echo.
echo ^> Virtual environment
if "%VENV_OK%"=="1" goto venv_ready

if exist "%VENV%" (
  echo   [!] the existing .venv is broken or was built on another machine - recreating it
  rmdir /s /q "%VENV%"
)
if "%MODE%"=="check" goto venv_missing_in_check

%PY% -m venv "%VENV%"
if errorlevel 1 goto venv_failed
if not exist "%VENV_PY%" goto venv_failed
echo   [ok] created .venv with Python %PYVER%
goto venv_ready

:venv_missing_in_check
echo   [!] .venv does not exist yet - run  setup.bat  to create it
goto check

:venv_ready
"%VENV_PY%" -c "import sys;print('   [ok] re-using .venv with Python ' + sys.version.split()[0])"

REM ------------------------------------------------ 3. dependencies
if "%MODE%"=="check" goto check

echo.
echo ^> App dependencies
"%VENV_PY%" -m pip install --quiet --upgrade pip setuptools wheel
if errorlevel 1 echo   [!] could not upgrade pip - continuing with the version already there

findstr /v /b /c:"llama-cpp-python" "%ROOT%\requirements.txt" > "%TEMP%\jmakhf-requirements.txt"
"%VENV_PY%" -m pip install --quiet -r "%TEMP%\jmakhf-requirements.txt"
if errorlevel 1 goto deps_failed
echo   [ok] pywebview, requests, psutil, huggingface_hub

"%VENV_PY%" -m pip install --quiet pypdf >nul 2>&1
if not errorlevel 1 echo        optional PDF reader for attachments: pypdf

REM ------------------------------------------------ 4. the engine
echo.
echo ^> Inference engine (llama-cpp-python)
if "%WITH_ENGINE%"=="0" (
  echo   [--] skipped, --no-engine was given
  goto check
)

"%VENV_PY%" -c "import llama_cpp" >nul 2>&1
if not errorlevel 1 goto engine_already

echo        a prebuilt wheel exists for Windows x64 - installing it
"%VENV_PY%" -m pip install --quiet --only-binary llama-cpp-python --extra-index-url "%WHEEL_INDEX%" "llama-cpp-python>=0.3.0"
if not errorlevel 1 goto engine_ok

echo   [!] no prebuilt wheel matched this Python version - falling back to a source build
echo        that needs the "Desktop development with C++" workload from
echo        https://visualstudio.microsoft.com/visual-cpp-build-tools/  plus CMake
echo        compiling takes roughly 5 to 20 minutes, once
echo.
"%VENV_PY%" -m pip install --no-binary llama-cpp-python "llama-cpp-python>=0.3.0"
if errorlevel 1 goto engine_failed
echo   [ok] compiled and installed
goto engine_verify

:engine_ok
echo   [ok] prebuilt wheel installed
goto engine_verify

:engine_already
"%VENV_PY%" -c "import llama_cpp;print('   [ok] already installed: llama-cpp-python ' + str(getattr(llama_cpp,'__version__','unknown')))"
goto check

:engine_verify
"%VENV_PY%" -c "import llama_cpp;print('   [ok] engine importable: llama-cpp-python ' + str(getattr(llama_cpp,'__version__','unknown')))"
if errorlevel 1 echo   [!] the engine installed but does not import - the app would report it as missing
goto check

REM ------------------------------------------------ 5. the verdict
:check
echo.
echo ^> Environment check
if not exist "%VENV_PY%" goto verdict

"%VENV_PY%" "%ROOT%\run.py" --check
"%VENV_PY%" -c "import webview, requests, psutil" >nul 2>&1
if errorlevel 1 (set "CORE_OK=0") else (set "CORE_OK=1")
"%VENV_PY%" -c "import llama_cpp" >nul 2>&1
if errorlevel 1 (set "ENGINE_OK=0") else (set "ENGINE_OK=1")

:verdict
echo.
echo Done
echo ------------------------------------------------------------
if "%MODE%"=="check" goto verdict_check
if not "%CORE_OK%"=="1" goto verdict_incomplete
if not "%ENGINE_OK%"=="1" goto verdict_noengine
echo   [ok] JMAK HF is ready to run
goto verdict_end
:verdict_check
echo        report only - nothing was changed
goto verdict_end
:verdict_noengine
echo   [!]  the app will open, but the inference engine is still missing - see the report above
goto verdict_end
:verdict_incomplete
echo   [!]  the install is incomplete - see the report above
:verdict_end

echo.
echo Start it:
echo        double-click  JMAK HF.bat
echo        or from a terminal:  .venv\Scripts\python run.py
echo.
echo Your models and chats are stored outside this folder:
echo        %%LOCALAPPDATA%%\JMAK HF
echo.
goto finish

REM ------------------------------------------------ errors
:no_python
echo   [x]  No Python 3.9 or newer was found.
echo.
echo        Install it from https://www.python.org/downloads/
echo        tick "Add python.exe to PATH" on the first screen, then run setup.bat again.
echo.
set "RC=1"
goto finish

:venv_failed
echo   [x]  Could not create .venv
echo        Try installing Python from python.org and run setup.bat again.
echo.
set "RC=1"
goto finish

:deps_failed
echo   [x]  Installing the dependencies failed.
echo        Check your network connection and run setup.bat again.
echo.
set "RC=1"
goto finish

:engine_failed
echo.
echo   [!]  the source build failed
echo        Usually a missing build tool. Confirm with:
echo          cmake --version
echo          and that the C++ build tools are installed.
echo        then run setup.bat again - it skips everything already done.
echo.
set "RC=1"
goto finish

:usage
echo.
echo JMAK HF - setup
echo.
echo   setup.bat              install, or repair an existing install
echo   setup.bat --check      report on the current install, change nothing
echo   setup.bat --rebuild    delete .venv and install from scratch
echo   setup.bat --no-engine  install everything except the inference engine
echo   setup.bat --no-pause   do not wait for a key at the end
echo   setup.bat --help       this text
echo.
echo macOS and Linux: run setup.sh instead.
echo.
goto finish

:finish
if "%NOPAUSE%"=="0" pause
endlocal & exit /b %RC%
