@echo off
REM Windows batch script to start the backend server
REM Make sure to set OLLAMA_API_KEY environment variable first

echo Starting Ollama Chatbot Backend...
echo.
echo Make sure OLLAMA_API_KEY is set in your environment!
echo.

cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

