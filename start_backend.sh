#!/bin/bash
# Linux/Mac script to start the backend server
# Make sure to set OLLAMA_API_KEY environment variable first

echo "Starting Ollama Chatbot Backend..."
echo ""
echo "Make sure OLLAMA_API_KEY is set in your environment!"
echo ""

cd backend
python3 -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

