# Ollama Streaming Chatbot

A full-stack streaming chatbot prototype with React frontend and FastAPI backend, integrated with Ollama for AI responses.

## Features

- **Real-time streaming**: Token-by-token streaming responses from Ollama
- **WebSocket communication**: Bidirectional communication between frontend and backend
- **Auto-reconnection**: Exponential backoff reconnection on connection loss
- **Stop streaming**: Cancel ongoing responses
- **Message history**: In-memory context management per user
- **Connection status**: Visual indicator of WebSocket connection state
- **Error handling**: Clear error messages for API key issues and network errors

## Prerequisites

- Python 3.10 or higher
- Node.js (optional, for serving frontend) or any static file server
- Ollama API access (local or hosted)
- `OLLAMA_API_KEY` environment variable (if required by your Ollama setup)

## Setup

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set environment variables:
```bash
# Windows (PowerShell)
$env:OLLAMA_API_KEY="your-api-key-here"
$env:OLLAMA_BASE_URL="http://localhost:11434"  # Optional, defaults to localhost:11434
$env:OLLAMA_MODEL="llama2"  # Optional, defaults to llama2

# Linux/Mac
export OLLAMA_API_KEY="your-api-key-here"
export OLLAMA_BASE_URL="http://localhost:11434"  # Optional
export OLLAMA_MODEL="llama2"  # Optional
```

**Note**: If your Ollama instance doesn't require an API key, you can skip setting `OLLAMA_API_KEY`, but the backend will return a 500 error. You may need to modify `backend/main.py` to make the API key optional if your setup doesn't require it.

5. Start the backend server:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The backend will be available at `http://localhost:8000`

### Frontend Setup

The frontend is a single HTML file that can be served in multiple ways:

#### Option 1: Python HTTP Server
```bash
cd frontend
python -m http.server 8080
```

#### Option 2: Node.js http-server
```bash
npm install -g http-server
cd frontend
http-server -p 8080
```

#### Option 3: VS Code Live Server
Open `frontend/index.html` in VS Code and use the Live Server extension.

#### Option 4: Direct file open
Simply open `frontend/index.html` in your browser (may have CORS limitations).

The frontend will be available at `http://localhost:8080` (or the port you choose).

**Important**: Update the `WS_URL` constant in `frontend/index.html` (line ~200) if your backend runs on a different port:
```javascript
const WS_URL = 'ws://localhost:8000/ws/chat';
```

## Configuration

### Ollama API Configuration

The backend code includes sections marked with `ADJUST THIS` comments where you may need to modify the code based on your Ollama API format:

1. **API Endpoint** (`backend/main.py`, line ~150):
   - Default: `/api/chat` (for chat completions)
   - Alternative: `/api/generate` (for text generation)
   - Adjust the `ollama_url` variable accordingly

2. **Request Payload** (`backend/main.py`, line ~152):
   - The current implementation uses the chat format with messages array
   - If using `/api/generate`, uncomment the alternative payload structure

3. **Response Parsing** (`backend/main.py`, line ~190):
   - Adjust the parsing logic based on your Ollama response format
   - Common fields: `message.content`, `response`, or `content`

### Environment Variables

- `OLLAMA_API_KEY`: Required if your Ollama instance requires authentication
- `OLLAMA_BASE_URL`: Defaults to `http://localhost:11434`
- `OLLAMA_MODEL`: Defaults to `llama2`

## Usage

1. Start the backend server (see Backend Setup)
2. Open the frontend in your browser
3. Wait for the connection status to show "Connected" (green dot)
4. Type a message and click "Send" or press Enter
5. Watch the assistant response stream in real-time
6. Use "Stop Streaming" to cancel an ongoing response
7. Use "Clear" to remove all messages
8. Use "New Conversation" to start fresh (generates new user ID)

## API Endpoints

### WebSocket: `ws://localhost:8000/ws/chat`

**Client Messages:**
```json
{
  "type": "message",
  "user_id": "uuid-string",
  "message": "Hello, how are you?"
}
```

```json
{
  "type": "stop",
  "user_id": "uuid-string"
}
```

**Server Responses:**
```json
{
  "type": "chunk",
  "data": "partial text",
  "meta": {
    "user_id": "uuid-string",
    "message_id": "uuid-string",
    "timestamp": "2024-01-01T12:00:00Z",
    "role": "assistant"
  }
}
```

```json
{
  "type": "done",
  "meta": {
    "user_id": "uuid-string",
    "message_id": "uuid-string",
    "timestamp": "2024-01-01T12:00:00Z",
    "role": "assistant"
  }
}
```

```json
{
  "type": "error",
  "error": "Error message here"
}
```

### HTTP: `GET /health`
Returns server health status and configuration.

## Testing

### Test 1: Basic Streaming
1. Send a message: "Tell me a joke"
2. Verify tokens appear incrementally in the UI
3. Verify completion message is received

### Test 2: Stop Streaming
1. Send a long query that will generate a lengthy response
2. Click "Stop Streaming" while response is generating
3. Verify streaming stops and control returns

### Test 3: Missing API Key
1. Stop backend
2. Unset `OLLAMA_API_KEY`
3. Restart backend
4. Send a message
5. Verify error banner appears with clear message

### Test 4: Reconnection
1. Start backend and frontend
2. Connect successfully
3. Stop backend
4. Verify frontend shows "Disconnected"
5. Restart backend
6. Verify automatic reconnection (or click "Reconnect")

## Troubleshooting

### Backend won't start
- Check Python version: `python --version` (needs 3.10+)
- Verify dependencies: `pip list`
- Check port 8000 is available

### Frontend can't connect
- Verify backend is running: `curl http://localhost:8000/health`
- Check WebSocket URL in `frontend/index.html`
- Check browser console for errors
- Verify CORS settings in backend

### No streaming response
- Check `OLLAMA_API_KEY` is set correctly
- Verify Ollama is running and accessible
- Check backend logs for errors
- Verify Ollama API endpoint format matches your setup (see Configuration section)

### API Key errors
- If your Ollama instance doesn't require an API key, you may need to modify `backend/main.py` to make the key optional
- Check the `validate_api_key()` function and adjust as needed

## Architecture Notes

- **Backend**: FastAPI with WebSocket support, async HTTP client for Ollama
- **Frontend**: React (via CDN), WebSocket client with auto-reconnect
- **Context Management**: In-memory storage of last N messages per user (configurable via `MAX_CONTEXT_MESSAGES`)
- **Streaming**: Token-by-token forwarding from Ollama to client
- **Cancellation**: Task cancellation for stop requests

## Future Enhancements

- Persistent message history (database)
- User authentication
- Multiple model selection
- SSE (Server-Sent Events) alternative implementation
- Rate limiting
- Message persistence across sessions

## License

This is a prototype/example project. Use as needed.

