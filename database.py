import os
from typing import Optional, List, Dict, Any
from datetime import datetime
from supabase import create_client, Client
from dotenv import load_dotenv
import json

from models import SessionCreate, SessionUpdate, SessionEventCreate, SessionStatus

# Load environment variables
load_dotenv()


class DatabaseClient:
    """Async-friendly Supabase database client for session and event management"""
    
    def __init__(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        
        if not self.supabase_url or not self.supabase_key:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
        
        self.client: Client = create_client(self.supabase_url, self.supabase_key)
    
    async def create_session(self, session_data: SessionCreate) -> Dict[str, Any]:
        """Create a new session record"""
        try:
            response = self.client.table("sessions").insert({
                "session_id": session_data.session_id,
                "user_id": session_data.user_id,
                "status": SessionStatus.ACTIVE.value
            }).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error creating session: {e}")
            raise
    
    async def update_session(self, session_id: str, update_data: SessionUpdate) -> Dict[str, Any]:
        """Update session metadata"""
        try:
            update_dict = {}
            
            if update_data.end_time:
                update_dict["end_time"] = update_data.end_time.isoformat()
            if update_data.duration_seconds is not None:
                update_dict["duration_seconds"] = update_data.duration_seconds
            if update_data.session_summary:
                update_dict["session_summary"] = update_data.session_summary
            if update_data.status:
                update_dict["status"] = update_data.status.value
            
            response = self.client.table("sessions").update(update_dict).eq(
                "session_id", session_id
            ).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error updating session: {e}")
            raise
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by session_id"""
        try:
            response = self.client.table("sessions").select("*").eq(
                "session_id", session_id
            ).execute()
            
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error getting session: {e}")
            return None
    
    async def create_event(self, event_data: SessionEventCreate) -> Dict[str, Any]:
        """Create a new session event"""
        try:
            response = self.client.table("session_events").insert({
                "session_id": event_data.session_id,
                "event_type": event_data.event_type.value,
                "event_data": event_data.event_data,
                "sequence_number": event_data.sequence_number,
                "metadata": event_data.metadata or {}
            }).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error creating event: {e}")
            raise
    
    async def get_session_events(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all events for a session, ordered by sequence number"""
        try:
            response = self.client.table("session_events").select("*").eq(
                "session_id", session_id
            ).order("sequence_number").execute()
            
            return response.data if response.data else []
        except Exception as e:
            print(f"Error getting session events: {e}")
            return []
    
    async def get_conversation_history(self, session_id: str) -> List[Dict[str, str]]:
        """Get formatted conversation history for LLM context"""
        events = await self.get_session_events(session_id)
        
        conversation = []
        for event in events:
            if event["event_type"] == "user_message":
                conversation.append({
                    "role": "user",
                    "content": event["event_data"].get("content", "")
                })
            elif event["event_type"] == "ai_response":
                conversation.append({
                    "role": "assistant",
                    "content": event["event_data"].get("content", "")
                })
        
        return conversation
