@echo off
REM Starts the KALAI web app on http://127.0.0.1:5173 (proxies /api to the backend on port 8000).
cd /d "%~dp0frontend"
if not exist node_modules call npm install
npm run dev
