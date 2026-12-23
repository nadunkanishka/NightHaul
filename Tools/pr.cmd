@echo off
rem Opens a pull request into dev, then starts the Unity test runner if it is not running.
rem Extra arguments go to "gh pr create", such as --fill or --title "..." --body "..."
gh pr create --base dev %* || exit /b 1
rem Hidden, because closing its window cancels the tests. Start-Process, not start:
rem the runner must not hold on to this script's output
powershell -NoProfile -Command "if (-not (Get-Process Runner.Listener -ErrorAction SilentlyContinue)) { Start-Process D:\actions-runner\run.cmd -WindowStyle Hidden }"
