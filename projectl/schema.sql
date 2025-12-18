-- ==============================================================================
-- REALTIME AI BACKEND - DATABASE SCHEMA
-- ==============================================================================
-- This schema creates two primary tables for managing conversational sessions
-- and their detailed event logs.
-- ==============================================================================

-- Drop tables if they exist (for clean setup)
DROP TABLE IF EXISTS session_events CASCADE;
DROP TABLE IF EXISTS sessions CASCADE;

-- ==============================================================================
-- TABLE: sessions
-- ==============================================================================
-- Stores high-level metadata about each conversational session
-- ==============================================================================
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    start_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    end_time TIMESTAMP WITH TIME ZONE,
    duration_seconds INTEGER,
    session_summary TEXT,
    status VARCHAR(50) DEFAULT 'active', -- active, completed, error
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Index for faster lookups by session_id
CREATE INDEX idx_sessions_session_id ON sessions(session_id);
CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_status ON sessions(status);

-- ==============================================================================
-- TABLE: session_events
-- ==============================================================================
-- Stores a granular, chronological log of all events during a session
-- Event types: user_message, ai_response, function_call, system_event
-- ==============================================================================
CREATE TABLE session_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id VARCHAR(255) NOT NULL,
    event_type VARCHAR(50) NOT NULL, -- user_message, ai_response, function_call, system_event
    event_data JSONB NOT NULL, -- Flexible JSON storage for event details
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    sequence_number INTEGER NOT NULL,
    metadata JSONB, -- Additional metadata (e.g., token count, latency)
    
    -- Foreign key constraint
    CONSTRAINT fk_session
        FOREIGN KEY(session_id) 
        REFERENCES sessions(session_id)
        ON DELETE CASCADE
);

-- Indexes for efficient querying
CREATE INDEX idx_session_events_session_id ON session_events(session_id);
CREATE INDEX idx_session_events_timestamp ON session_events(timestamp);
CREATE INDEX idx_session_events_type ON session_events(event_type);
CREATE INDEX idx_session_events_sequence ON session_events(session_id, sequence_number);

-- ==============================================================================
-- FUNCTION: Auto-update updated_at timestamp
-- ==============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to automatically update the updated_at column
CREATE TRIGGER update_sessions_updated_at
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ==============================================================================
-- HELPFUL QUERIES FOR TESTING
-- ==============================================================================
-- View all sessions with their event count:
-- SELECT s.session_id, s.user_id, s.status, s.duration_seconds, 
--        COUNT(e.id) as event_count, s.start_time, s.end_time
-- FROM sessions s
-- LEFT JOIN session_events e ON s.session_id = e.session_id
-- GROUP BY s.id
-- ORDER BY s.start_time DESC;

-- View all events for a specific session:
-- SELECT event_type, event_data, timestamp, sequence_number
-- FROM session_events
-- WHERE session_id = 'your-session-id-here'
-- ORDER BY sequence_number;
