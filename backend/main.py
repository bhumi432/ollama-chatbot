"""
FastAPI backend for streaming chatbot with Ollama integration.
Handles WebSocket connections and streams responses from Ollama API.

Alternative SSE (Server-Sent Events) Implementation:
To use SSE instead of WebSocket, you can add a route like:

@app.get("/sse/chat")
async def sse_chat(request: Request):
    async def event_generator():
        # Read query params: ?user_id=...&message=...
        user_id = request.query_params.get("user_id")
        message = request.query_params.get("message")
        
        # Validate and process similar to WebSocket
        # Stream chunks using yield f"data: {json.dumps(chunk)}\n\n"
        # Format: "data: {...}\n\n" for each chunk
        
    return StreamingResponse(event_generator(), media_type="text/event-stream")

Frontend would use EventSource:
const eventSource = new EventSource('/sse/chat?user_id=...&message=...');
eventSource.onmessage = (event) => { const data = JSON.parse(event.data); ... };
"""

import os
import json
import uuid
import asyncio
from datetime import datetime, timezone
from typing import Dict, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
import uvicorn
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

app = FastAPI(title="Ollama Streaming Chatbot")

# CORS configuration for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")  # Default model, can be overridden via env var

# In-memory message history per user (last N messages for context)
# Format: {user_id: [{"role": "user|assistant", "content": "...", "timestamp": "..."}, ...]}
user_contexts: Dict[str, list] = {}
MAX_CONTEXT_MESSAGES = 10

# Active streaming tasks for cancellation
active_streams: Dict[str, asyncio.Task] = {}


def get_ollama_headers() -> dict:
    """Get headers for Ollama API requests."""
    headers = {"Content-Type": "application/json"}
    if OLLAMA_API_KEY:
        headers["Authorization"] = f"Bearer {OLLAMA_API_KEY}"
    return headers


def validate_api_key():
    """Validate that OLLAMA_API_KEY is set."""
    if not OLLAMA_API_KEY:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "OLLAMA_API_KEY environment variable is not set",
                "message": "Please set OLLAMA_API_KEY in your environment"
            }
        )


@app.get("/")
async def root():
    """Health check endpoint."""
    return HTMLResponse("""
    <html>
        <head><title>Ollama Chatbot API</title></head>
        <body>
            <h1>Ollama Streaming Chatbot API</h1>
            <p>WebSocket endpoint: <code>ws://localhost:8000/ws/chat</code></p>
            <p>Status: {"running": true}</p>
        </body>
    </html>
    """)


@app.get("/health")
async def health():
    """Health check JSON endpoint."""
    return {
        "status": "healthy",
        "ollama_configured": OLLAMA_API_KEY is not None,
        "model": OLLAMA_MODEL
    }


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """
    WebSocket endpoint for streaming chat.
    
    Client messages:
    - {"type": "message", "user_id": "<uuid>", "message": "Hello"}
    - {"type": "stop", "user_id": "<uuid>"}
    
    Server responses:
    - {"type": "chunk", "data": "...", "meta": {...}}
    - {"type": "done", "meta": {...}}
    - {"type": "error", "error": "..."}
    """
    await websocket.accept()
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "error": "Invalid JSON format"
                })
                continue
            
            msg_type = message.get("type")
            user_id = message.get("user_id")
            
            if not user_id:
                await websocket.send_json({
                    "type": "error",
                    "error": "user_id is required"
                })
                continue
            
            if msg_type == "message":
                user_message = message.get("message", "")
                if not user_message:
                    await websocket.send_json({
                        "type": "error",
                        "error": "message field is required"
                    })
                    continue
                
                # Validate API key
                try:
                    validate_api_key()
                except HTTPException as e:
                    await websocket.send_json({
                        "type": "error",
                        "error": e.detail.get("error", "API key not configured")
                    })
                    continue
                
                # Store user message in context
                message_id = str(uuid.uuid4())
                timestamp = datetime.now(timezone.utc).isoformat()
                
                if user_id not in user_contexts:
                    user_contexts[user_id] = []
                
                user_contexts[user_id].append({
                    "role": "user",
                    "content": user_message,
                    "timestamp": timestamp,
                    "message_id": message_id
                })
                
                # Keep only last N messages
                if len(user_contexts[user_id]) > MAX_CONTEXT_MESSAGES * 2:
                    user_contexts[user_id] = user_contexts[user_id][-MAX_CONTEXT_MESSAGES * 2:]
                
                # Create streaming task
                stream_task = asyncio.create_task(
                    stream_ollama_response(
                        websocket, user_id, user_message, message_id, timestamp
                    )
                )
                active_streams[user_id] = stream_task
                
            elif msg_type == "stop":
                # Cancel active stream for this user
                if user_id in active_streams:
                    task = active_streams[user_id]
                    if not task.done():
                        task.cancel()
                        try:
                            await task
                        except asyncio.CancelledError:
                            pass
                    del active_streams[user_id]
                    await websocket.send_json({
                        "type": "done",
                        "meta": {
                            "user_id": user_id,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "role": "assistant",
                            "cancelled": True
                        }
                    })
            else:
                await websocket.send_json({
                    "type": "error",
                    "error": f"Unknown message type: {msg_type}"
                })
                
    except WebSocketDisconnect:
        # Clean up active streams for this connection
        # Note: In a production system, you'd track which user_id belongs to which connection
        print("WebSocket disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "error": str(e)
            })
        except:
            pass


async def stream_ollama_response(
    websocket: WebSocket,
    user_id: str,
    user_message: str,
    message_id: str,
    timestamp: str
):
    """
    Stream response from Ollama API to WebSocket client.
    
    NOTE: This implementation assumes Ollama's API format. You may need to adjust:
    - The request body structure
    - The response parsing
    - The endpoint URL
    
    Common Ollama API formats:
    - POST /api/generate (streaming)
    - POST /api/chat (streaming)
    
    Adjust the endpoint and payload below based on your Ollama setup.
    """
    try:
        # Build context from previous messages
        context = user_contexts.get(user_id, [])
        context_messages = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in context[-MAX_CONTEXT_MESSAGES:]
        ]
        
        # Ollama API request payload
        # ADJUST THIS SECTION based on your Ollama API format
        ollama_url = f"{OLLAMA_BASE_URL}/api/chat"
        payload = {
            "model": OLLAMA_MODEL,
            "messages": context_messages + [
                {"role": "user", "content": user_message}
            ],
            "stream": True
        }
        
        # Alternative: If using /api/generate instead of /api/chat:
        # ollama_url = f"{OLLAMA_BASE_URL}/api/generate"
        # payload = {
        #     "model": OLLAMA_MODEL,
        #     "prompt": user_message,
        #     "stream": True,
        #     "context": context  # if supported
        # }
        
        headers = get_ollama_headers()
        
        # Stream response from Ollama
        async with httpx.AsyncClient(timeout=300.0) as client:
            async with client.stream(
                "POST",
                ollama_url,
                json=payload,
                headers=headers
            ) as response:
                if response.status_code != 200:
                    error_text = await response.aread()
                    error_msg = error_text.decode()
                    # Parse JSON error if possible for better error messages
                    try:
                        error_json = json.loads(error_msg)
                        if "error" in error_json:
                            error_msg = error_json["error"]
                    except:
                        pass
                    raise Exception(f"Ollama API error {response.status_code}: {error_msg}")
                
                assistant_message_id = str(uuid.uuid4())
                full_response = ""
                
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    
                    # Check if task was cancelled
                    if asyncio.current_task().cancelled():
                        break
                    
                    try:
                        # Ollama typically returns JSON lines
                        chunk_data = json.loads(line)
                        
                        # Parse Ollama response format
                        # ADJUST THIS based on actual Ollama response structure
                        chunk_text = ""
                        if "message" in chunk_data and "content" in chunk_data["message"]:
                            chunk_text = chunk_data["message"]["content"]
                        elif "response" in chunk_data:
                            chunk_text = chunk_data["response"]
                        elif "content" in chunk_data:
                            chunk_text = chunk_data["content"]
                        
                        if chunk_text:
                            full_response += chunk_text
                            
                            # Send chunk to client
                            await websocket.send_json({
                                "type": "chunk",
                                "data": chunk_text,
                                "meta": {
                                    "user_id": user_id,
                                    "message_id": assistant_message_id,
                                    "timestamp": datetime.now(timezone.utc).isoformat(),
                                    "role": "assistant"
                                }
                            })
                        
                        # Check if this is the final chunk
                        if chunk_data.get("done", False):
                            break
                            
                    except json.JSONDecodeError:
                        # Skip invalid JSON lines
                        continue
                    except Exception as e:
                        print(f"Error processing chunk: {e}")
                        continue
                
                # Store assistant response in context
                if full_response and user_id in user_contexts:
                    user_contexts[user_id].append({
                        "role": "assistant",
                        "content": full_response,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "message_id": assistant_message_id
                    })
                
                # Send completion message
                await websocket.send_json({
                    "type": "done",
                    "meta": {
                        "user_id": user_id,
                        "message_id": assistant_message_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "role": "assistant"
                    }
                })
                
    except asyncio.CancelledError:
        # Stream was cancelled
        print(f"Stream cancelled for user {user_id}")
        raise
    except Exception as e:
        print(f"Error streaming from Ollama: {e}")
        await websocket.send_json({
            "type": "error",
            "error": f"Failed to stream response: {str(e)}"
        })
    finally:
        # Clean up active stream
        if user_id in active_streams:
            del active_streams[user_id]


@app.post("/chat")
async def chat_http(request: dict):
    """
    Non-streaming HTTP endpoint for chat (alternative to WebSocket).
    Returns full response after completion.
    """
    validate_api_key()
    
    user_id = request.get("user_id")
    message = request.get("message")
    
    if not user_id or not message:
        raise HTTPException(status_code=400, detail="user_id and message are required")
    
    # Similar logic to WebSocket but return full response
    # Implementation omitted for brevity - can be added if needed
    return {"message": "Use WebSocket endpoint /ws/chat for streaming"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

