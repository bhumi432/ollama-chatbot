# How to Set the OLLAMA_API_KEY

There are **three ways** to set the API key. Choose the method that works best for you:

## Method 1: Using a `.env` file (Recommended)

This is the easiest and most secure method for local development.

1. Navigate to the `backend` folder:
   ```bash
   cd backend
   ```

2. Create a file named `.env` (not `.env.example`):
   ```bash
   # Windows
   copy .env.example .env
   
   # Linux/Mac
   cp .env.example .env
   ```

3. Open the `.env` file in a text editor and replace `your-api-key-here` with your actual API key:
   ```
   OLLAMA_API_KEY=your-actual-api-key-here
   ```

4. The backend will automatically load this file when it starts.

**Note**: The `.env` file is already in `.gitignore`, so it won't be committed to version control.

---

## Method 2: Set Environment Variable in Terminal (Temporary)

This sets the variable only for the current terminal session.

### Windows (PowerShell):
```powershell
$env:OLLAMA_API_KEY="your-api-key-here"
```

### Windows (Command Prompt):
```cmd
set OLLAMA_API_KEY=your-api-key-here
```

### Linux/Mac:
```bash
export OLLAMA_API_KEY="your-api-key-here"
```

Then start the backend in the same terminal:
```bash
cd backend
uvicorn main:app --reload --port 8000
```

---

## Method 3: Set System Environment Variable (Permanent)

This makes the variable available system-wide.

### Windows:
1. Press `Win + X` and select "System"
2. Click "Advanced system settings"
3. Click "Environment Variables"
4. Under "User variables" or "System variables", click "New"
5. Variable name: `OLLAMA_API_KEY`
6. Variable value: `your-api-key-here`
7. Click OK and restart your terminal/IDE

### Linux/Mac:
Add to your shell profile file (`~/.bashrc`, `~/.zshrc`, or `~/.profile`):
```bash
export OLLAMA_API_KEY="your-api-key-here"
```

Then reload your shell:
```bash
source ~/.bashrc  # or source ~/.zshrc
```

---

## Verify the API Key is Set

You can verify the API key is loaded by checking the backend health endpoint:

```bash
curl http://localhost:8000/health
```

Or check the backend logs when it starts - it will show if the API key is configured.

---

## Important Notes

- **If your Ollama instance doesn't require an API key**: You may need to modify `backend/main.py` to make the API key optional. Look for the `validate_api_key()` function.

- **Security**: Never commit your `.env` file or share your API key publicly.

- **Priority**: The backend checks environment variables in this order:
  1. System environment variables
  2. `.env` file in the `backend` folder
  3. Default values (if any)

---

## Troubleshooting

**Backend shows "API key not configured" error:**
- Make sure the `.env` file is in the `backend` folder (not the root folder)
- Check that the variable name is exactly `OLLAMA_API_KEY` (case-sensitive)
- Restart the backend server after setting the variable
- Verify the `.env` file doesn't have quotes around the value (unless the API key itself contains spaces)

**Still having issues?**
- Check the backend console output for error messages
- Verify the `.env` file format is correct (no spaces around the `=` sign)
- Try Method 2 (terminal variable) to test if the issue is with the `.env` file

