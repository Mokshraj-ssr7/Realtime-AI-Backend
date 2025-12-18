import os
import json
import asyncio
from datetime import datetime
from typing import Dict, Set
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from dotenv import load_dotenv

from database import DatabaseClient
from llm import LLMClient
from models import (
    SessionCreate, SessionUpdate, SessionEventCreate,
    EventType, SessionStatus, WebSocketMessage
)

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Realtime AI Backend",
    description="High-performance WebSocket-based conversational AI with Supabase persistence",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize clients
db_client = DatabaseClient()
llm_client = LLMClient()

# Active connections tracker
active_connections: Dict[str, WebSocket] = {}


class SessionManager:
    """Manages individual WebSocket session state"""
    
    def __init__(self, session_id: str, user_id: str, websocket: WebSocket):
        self.session_id = session_id
        self.user_id = user_id
        self.websocket = websocket
        self.sequence_number = 0
        self.start_time = datetime.now()
        self.conversation_history: list = []
    
    def get_next_sequence(self) -> int:
        """Get next sequence number for events"""
        self.sequence_number += 1
        return self.sequence_number
    
    async def log_event(
        self,
        event_type: EventType,
        event_data: Dict,
        metadata: Dict = None
    ):
        """Log an event to the database"""
        try:
            event = SessionEventCreate(
                session_id=self.session_id,
                event_type=event_type,
                event_data=event_data,
                sequence_number=self.get_next_sequence(),
                metadata=metadata or {}
            )
            await db_client.create_event(event)
        except Exception as e:
            print(f"Error logging event: {e}")
    
    async def send_message(self, message: Dict):
        """Send message to client"""
        try:
            await self.websocket.send_json(message)
        except Exception as e:
            print(f"Error sending message: {e}")


async def process_session_completion(session_id: str, user_id: str):
    """
    Post-session processing: Generate summary and update session record.
    This runs asynchronously after WebSocket disconnection.
    """
    try:
        print(f"Starting post-session processing for {session_id}")
        
        # Get conversation history
        conversation_history = await db_client.get_conversation_history(session_id)
        
        if not conversation_history:
            print(f"No conversation history found for {session_id}")
            return
        
        # Generate summary using LLM
        print(f"Generating summary for {session_id}")
        summary = await llm_client.generate_session_summary(conversation_history)
        
        # Get session to calculate duration
        session = await db_client.get_session(session_id)
        if session:
            start_time = datetime.fromisoformat(session["start_time"].replace('Z', '+00:00'))
            end_time = datetime.now()
            duration_seconds = int((end_time - start_time).total_seconds())
            
            # Update session with summary and completion info
            update_data = SessionUpdate(
                end_time=end_time,
                duration_seconds=duration_seconds,
                session_summary=summary,
                status=SessionStatus.COMPLETED
            )
            
            await db_client.update_session(session_id, update_data)
            print(f"Session {session_id} completed. Duration: {duration_seconds}s")
            print(f"Summary: {summary}")
    
    except Exception as e:
        print(f"Error in post-session processing: {e}")
        # Mark session as error
        try:
            await db_client.update_session(
                session_id,
                SessionUpdate(status=SessionStatus.ERROR)
            )
        except:
            pass


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve simple frontend"""
    try:
        with open("index.html", "r") as f:
            return f.read()
    except FileNotFoundError:
        return """
        <html>
            <head><title>Realtime AI Backend</title></head>
            <body>
                <h1>Realtime AI Backend</h1>
                <p>WebSocket endpoint available at: <code>ws://localhost:8000/ws/session/{session_id}</code></p>
                <p>Create index.html for a web interface.</p>
            </body>
        </html>
        """


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_connections": len(active_connections),
        "timestamp": datetime.now().isoformat()
    }


@app.websocket("/ws/session/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, user_id: str = "default_user"):
    """
    Main WebSocket endpoint for real-time conversational sessions.
    
    Parameters:
        session_id: Unique session identifier
        user_id: User identifier (query parameter)
    """
    await websocket.accept()
    
    # Create session manager
    session_manager = SessionManager(session_id, user_id, websocket)
    active_connections[session_id] = websocket
    
    try:
        # Create session record in database
        await db_client.create_session(
            SessionCreate(session_id=session_id, user_id=user_id)
        )
        
        # Log session start event
        await session_manager.log_event(
            EventType.SYSTEM_EVENT,
            {"event": "session_started", "user_id": user_id}
        )
        
        # Send welcome message
        await session_manager.send_message({
            "type": "system",
            "content": "Connected! Send a message to start chatting.",
            "session_id": session_id
        })
        
        # Main message loop
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message_data = json.loads(data)
                message_type = message_data.get("type", "message")
                message_content = message_data.get("content", "")
                
                if message_type == "message" and message_content:
                    # Log user message
                    await session_manager.log_event(
                        EventType.USER_MESSAGE,
                        {"content": message_content},
                        {"timestamp": datetime.now().isoformat()}
                    )
                    
                    # Add to conversation history
                    session_manager.conversation_history.append({
                        "role": "user",
                        "content": message_content
                    })
                    
                    # Stream LLM response
                    full_response = ""
                    function_calls = []
                    
                    async for chunk in llm_client.stream_response(
                        session_manager.conversation_history
                    ):
                        chunk_type = chunk.get("type")
                        
                        if chunk_type == "token":
                            # Stream token to client
                            await session_manager.send_message({
                                "type": "token",
                                "content": chunk.get("content", "")
                            })
                            full_response += chunk.get("content", "")
                        
                        elif chunk_type == "function_call":
                            # Notify client of function call
                            func_data = chunk.get("data", {})
                            await session_manager.send_message({
                                "type": "function_call",
                                "data": func_data
                            })
                            
                            # Log function call event
                            await session_manager.log_event(
                                EventType.FUNCTION_CALL,
                                func_data
                            )
                            function_calls.append(func_data)
                        
                        elif chunk_type == "function_result":
                            # Send function result to client
                            await session_manager.send_message({
                                "type": "function_result",
                                "data": chunk.get("data", {})
                            })
                        
                        elif chunk_type == "complete":
                            # Send completion signal
                            await session_manager.send_message({
                                "type": "complete"
                            })
                        
                        elif chunk_type == "error":
                            # Send error to client
                            await session_manager.send_message({
                                "type": "error",
                                "content": chunk.get("content", "Unknown error")
                            })
                    
                    # Log AI response
                    if full_response:
                        await session_manager.log_event(
                            EventType.AI_RESPONSE,
                            {
                                "content": full_response,
                                "function_calls": function_calls
                            },
                            {
                                "response_length": len(full_response),
                                "num_function_calls": len(function_calls)
                            }
                        )
                        
                        # Add to conversation history
                        session_manager.conversation_history.append({
                            "role": "assistant",
                            "content": full_response
                        })
                
                elif message_type == "ping":
                    # Handle ping/keepalive
                    await session_manager.send_message({"type": "pong"})
            
            except json.JSONDecodeError:
                await session_manager.send_message({
                    "type": "error",
                    "content": "Invalid JSON message"
                })
    
    except WebSocketDisconnect:
        print(f"Client disconnected: {session_id}")
    
    except Exception as e:
        print(f"Error in WebSocket connection: {e}")
        await session_manager.send_message({
            "type": "error",
            "content": f"Server error: {str(e)}"
        })
    
    finally:
        # Clean up connection
        if session_id in active_connections:
            del active_connections[session_id]
        
        # Log session end
        try:
            await session_manager.log_event(
                EventType.SYSTEM_EVENT,
                {"event": "session_ended"}
            )
        except:
            pass
        
        # Trigger post-session processing asynchronously
        asyncio.create_task(process_session_completion(session_id, user_id))


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    
    print(f"Starting Realtime AI Backend on {host}:{port}")
    print(f"WebSocket endpoint: ws://{host}:{port}/ws/session/{{session_id}}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
