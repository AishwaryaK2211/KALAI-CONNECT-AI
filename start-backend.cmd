@echo off
REM Starts the KALAI API from the backend folder (required so "app" and backend\.env are found).
cd /d "%~dp0backend"
python -m alembic upgrade head || goto :error
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
goto :eof
:error
echo Database migration failed - see the message above. The server was not started.
exit /b 1
