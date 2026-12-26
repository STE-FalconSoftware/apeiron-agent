@echo off
rem Generated with the engine; an edit here is lost at the next plugin update.
rem The plugin's MCP server command (.mcp.json, key `ngine`). It runs `ngine` with these arguments
rem and stdio passed through, found on PATH, else in the default install folder
rem %LOCALAPPDATA%\Programs\Ngine\bin
rem so a fresh install works before the client restarts. With no `ngine` it serves the "engine
rem unavailable" MCP answers `ngine` itself gives when it cannot start (initialize carries the
rem reason as instructions, one tool `engine_unavailable`), so the agent reads what to install instead
rem of a closed connection. It never downloads or installs anything.
rem Windows picks this file for the extension-less command in .mcp.json (PATHEXT). No labels:
rem a batch file checked out with LF endings misreads labels, never plain lines.
setlocal
set "NGINE_EXE="
for %%I in (ngine.exe) do set "NGINE_EXE=%%~$PATH:I"
if not defined NGINE_EXE if exist "%LOCALAPPDATA%\Programs\Ngine\bin\ngine.exe" set "NGINE_EXE=%LOCALAPPDATA%\Programs\Ngine\bin\ngine.exe"
if defined NGINE_EXE "%NGINE_EXE%" %*
if defined NGINE_EXE exit /b %ERRORLEVEL%
set "NGINE_LAUNCHER_PS1=%~dp0launch-ngine.ps1"
powershell.exe -NoLogo -NoProfile -NonInteractive -Command "iex ([IO.File]::ReadAllText($env:NGINE_LAUNCHER_PS1))"
exit /b %ERRORLEVEL%
