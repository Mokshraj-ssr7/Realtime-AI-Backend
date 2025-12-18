from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    """Types of events that can occur during a session"""
    USER_MESSAGE = "user_message"
    AI_RESPONSE = "ai_response"
    FUNCTION_CALL = "function_call"
    SYSTEM_EVENT = "system_event"


class SessionStatus(str, Enum):
    """Session status states"""
    ACTIVE = "active"
    COMPLETED = "completed"
    ERROR = "error"


class SessionCreate(BaseModel):
    """Model for creating a new session"""
    session_id: str
    user_id: str


class SessionUpdate(BaseModel):
    """Model for updating session metadata"""
    end_time: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    session_summary: Optional[str] = None
    status: Optional[SessionStatus] = None


class SessionEventCreate(BaseModel):
    """Model for creating a session event"""
    session_id: str
    event_type: EventType
    event_data: Dict[str, Any]
    sequence_number: int
    metadata: Optional[Dict[str, Any]] = None


class WebSocketMessage(BaseModel):
    """Model for WebSocket messages from client"""
    type: str  # "message", "ping", etc.
    content: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class StreamChunk(BaseModel):
    """Model for streaming response chunks"""
    type: str  # "token", "function_call", "complete", "error"
    content: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class FunctionCallRequest(BaseModel):
    """Model for function call requests"""
    function_name: str
    arguments: Dict[str, Any]


class FunctionCallResponse(BaseModel):
    """Model for function call responses"""
    function_name: str
    result: Any
    success: bool
    error: Optional[str] = None
