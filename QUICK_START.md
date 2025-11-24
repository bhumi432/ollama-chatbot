# Quick Start Commands

## Step-by-Step: Starting the Application

### Prerequisites Check
Make sure you have:
- Python 3.10+ installed
- Dependencies installed (run once)
- `.env` file configured in `backend/` folder with `OLLAMA_API_KEY`

---

## Windows (PowerShell)

### 1. Install Dependencies (First Time Only)
```powershell
cd "C:\Users\BHUMI\OneDrive\Desktop\ollama chatbot\backend"
pip install -r requirements.txt
```

### 2. Start Backend Server
Open a **new PowerShell terminal** and run:
```powershell
cd "C:\Users\BHUMI\OneDrive\Desktop\ollama chatbot\backend"
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Keep this terminal open!** The backend will run here.

### 3. Start Frontend Server
Open a **second PowerShell terminal** and run:
```powershell
cd "C:\Users\BHUMI\OneDrive\Desktop\ollama chatbot\frontend"
python -m http.server 8080
```

**Keep this terminal open too!** The frontend will run here.

### 4. Open in Browser
Open your browser and go to:
```
http://localhost:8080
```

---

## Alternative: Using the Startup Scripts

### Windows (Backend Only)
Double-click `start_backend.bat` or run:
```powershell
.\start_backend.bat
```

---

## Linux/Mac

### 1. Install Dependencies (First Time Only)
```bash
cd backend
pip install -r requirements.txt
```

### 2. Start Backend Server
```bash
cd backend
python3 -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Start Frontend Server
In a new terminal:
```bash
cd frontend
python3 -m http.server 8080
```

### 4. Open in Browser
```
http://localhost:8080
```

---

## Quick Reference

| Component | URL | Port |
|-----------|-----|------|
| Backend API | http://localhost:8000 | 8000 |
| Frontend | http://localhost:8080 | 8080 |
| Health Check | http://localhost:8000/health | 8000 |

---

## Verify It's Working

1. **Check Backend**: Open http://localhost:8000/health
   - Should show: `{"status":"healthy","ollama_configured":true,"model":"llama3.2:1b"}`

2. **Check Frontend**: Open http://localhost:8080
   - Should show the chatbot interface
   - Connection status should be "Connected" (green dot)

3. **Test Chat**: Type a message and send it
   - Should see streaming response from the AI

---

## Stopping the Application

- Press `Ctrl+C` in each terminal window to stop the servers
- Or simply close the terminal windows

---

## Troubleshooting

**Backend won't start:**
- Check if port 8000 is already in use
- Verify Python version: `python --version` (needs 3.10+)
- Check if `.env` file exists in `backend/` folder

**Frontend can't connect:**
- Make sure backend is running first
- Check browser console for errors (F12)
- Verify WebSocket URL in `frontend/index.html` matches backend port

**Model not found error:**
- Check available models: `curl http://localhost:11434/api/tags`
- Update `OLLAMA_MODEL` in `backend/.env` to match an available model

