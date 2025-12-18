# 🚀 Realtime AI Backend

A high-performance, asynchronous Python backend that implements real-time conversational AI with WebSocket communication, LLM streaming, function calling, and Supabase persistence.

## 📋 Overview

This project demonstrates enterprise-grade backend patterns for building conversational AI applications:

- **Real-time Communication**: WebSocket-based bidirectional streaming
- **LLM Integration**: OpenAI GPT-4 with streaming responses and function calling
- **Async Architecture**: FastAPI with full async/await support
- **Data Persistence**: Supabase PostgreSQL for session and event logging
- **Post-Session Automation**: Automatic conversation summarization using LLM

## ✨ Key Features

### 1. Real-time Session & Streaming
- WebSocket endpoint: `ws://localhost:8000/ws/session/{session_id}`
- Instant token-by-token streaming of LLM responses
- Low-latency bidirectional communication
- Connection state management

### 2. Complex LLM Interaction (Function Calling)
The system implements OpenAI's function calling capability with multiple tools:

- **`get_current_weather`**: Fetch weather data for any location
- **`search_database`**: Search product/service database
- **`calculate_price`**: Calculate pricing with discounts
- **`get_user_profile`**: Retrieve user profile information

The LLM automatically decides when to call these functions based on user queries, executes them, and incorporates the results into its responses.

### 3. Supabase Persistence
Complete conversation tracking with two-table schema:

**Sessions Table**: High-level session metadata
- Session ID, User ID, timestamps
- Duration, status, AI-generated summary

**Session Events Table**: Granular event log
- All user messages, AI responses
- Function calls and system events
- Chronological sequence tracking

### 4. Post-Session Processing
Upon WebSocket disconnection:
- Automatically triggers async processing task
- Retrieves full conversation history
- Uses LLM to generate concise session summary
- Updates session record with summary and duration

## 🛠️ Technology Stack

- **Framework**: FastAPI (async Python web framework)
- **WebSockets**: Native FastAPI WebSocket support
- **LLM**: OpenAI GPT-4 Turbo with streaming
- **Database**: Supabase (PostgreSQL)
- **Runtime**: Python 3.8+ with asyncio
- **Frontend**: Vanilla HTML/CSS/JavaScript

## 📦 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Supabase account ([supabase.com](https://supabase.com))
- OpenAI API key ([platform.openai.com](https://platform.openai.com))

### Step 1: Clone the Repository
```bash
git clone <your-repo-url>
cd projectl
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Create a `.env` file in the project root:

```env
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-anon-key

# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key

# Application Settings (optional)
HOST=0.0.0.0
PORT=8000
```

**How to get your credentials:**

**Supabase:**
1. Create account at [supabase.com](https://supabase.com)
2. Create a new project
3. Go to Settings > API
4. Copy `Project URL` (SUPABASE_URL)
5. Copy `anon/public` key (SUPABASE_KEY)

**OpenAI:**
1. Sign up at [platform.openai.com](https://platform.openai.com)
2. Go to API Keys section
3. Create new secret key
4. Copy the key (starts with `sk-`)

### Step 5: Set Up Database Schema

1. Open your Supabase project dashboard
2. Go to the SQL Editor
3. Copy the contents of `schema.sql`
4. Execute the SQL to create tables and indexes

**Or use the Supabase CLI:**
```bash
# Install Supabase CLI
npm install -g supabase

# Login
supabase login

# Link to your project
supabase link --project-ref your-project-ref

# Run migration
supabase db push --include-schema
```

## 🗄️ Database Schema

### Sessions Table
```sql
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    start_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    end_time TIMESTAMP WITH TIME ZONE,
    duration_seconds INTEGER,
    session_summary TEXT,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Session Events Table
```sql
CREATE TABLE session_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id VARCHAR(255) NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    event_data JSONB NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    sequence_number INTEGER NOT NULL,
    metadata JSONB,
    CONSTRAINT fk_session FOREIGN KEY(session_id) 
        REFERENCES sessions(session_id) ON DELETE CASCADE
);
```

**Event Types:**
- `user_message`: User input
- `ai_response`: AI assistant response
- `function_call`: Function/tool execution
- `system_event`: System-level events

## 🚀 Running the Application

### Start the Backend Server
```bash
python main.py
```

The server will start on `http://localhost:8000`

**Endpoints:**
- WebSocket: `ws://localhost:8000/ws/session/{session_id}?user_id={user_id}`
- Health Check: `http://localhost:8000/health`
- Frontend: `http://localhost:8000/`

### Alternative: Using Uvicorn Directly
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 🖥️ Using the Frontend

1. Open browser to `http://localhost:8000`
2. Enter a User ID (or use default)
3. Click "Connect" to start a new session
4. Start chatting with the AI assistant

**Try these example prompts:**
- "What's the weather in San Francisco?"
- "Search for products with 'premium' in the name"
- "Calculate the price for 5 items at $29.99 with 15% discount"
- "Show me my user profile"

## 🧪 Testing with WebSocket Clients

### Using `wscat` (Node.js)
```bash
npm install -g wscat
wscat -c "ws://localhost:8000/ws/session/test_session_123?user_id=test_user"

# Send a message
{"type": "message", "content": "What's the weather in London?"}
```

### Using Python Script
```python
import asyncio
import websockets
import json

async def test_connection():
    uri = "ws://localhost:8000/ws/session/test_123?user_id=user_001"
    
    async with websockets.connect(uri) as websocket:
        # Send message
        await websocket.send(json.dumps({
            "type": "message",
            "content": "Hello, what can you do?"
        }))
        
        # Receive responses
        async for message in websocket:
            data = json.loads(message)
            print(f"Received: {data}")
            
            if data.get("type") == "complete":
                break

asyncio.run(test_connection())
```

## 📊 Monitoring Sessions

### View Active Sessions in Supabase

```sql
-- All sessions with event count
SELECT 
    s.session_id, 
    s.user_id, 
    s.status, 
    s.duration_seconds,
    COUNT(e.id) as event_count,
    s.start_time,
    s.end_time,
    s.session_summary
FROM sessions s
LEFT JOIN session_events e ON s.session_id = e.session_id
GROUP BY s.id
ORDER BY s.start_time DESC;
```

### View Conversation History

```sql
-- Events for specific session
SELECT 
    event_type,
    event_data->>'content' as content,
    timestamp,
    sequence_number
FROM session_events
WHERE session_id = 'your-session-id-here'
ORDER BY sequence_number;
```

## 🏗️ Project Structure

```
projectl/
├── main.py                 # FastAPI app with WebSocket endpoint
├── models.py               # Pydantic models for data validation
├── database.py             # Supabase client and database operations
├── llm.py                  # OpenAI client with streaming and function calling
├── tools.py                # Function definitions for LLM function calling
├── requirements.txt        # Python dependencies
├── schema.sql              # Supabase database schema
├── index.html              # Simple web frontend
├── .env                    # Environment variables (create from .env.example)
├── .env.example            # Environment variables template
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

## 🎯 Design Choices

### 1. FastAPI over Quart
**Chosen**: FastAPI
**Reason**: 
- Better ecosystem and community support
- Native async/await support
- Excellent WebSocket implementation
- Built-in OpenAPI documentation
- Better type hinting with Pydantic

### 2. Function Calling Implementation
**Approach**: OpenAI's native function calling
**Reason**:
- Reliable and well-documented
- Automatic function selection by LLM
- Seamless integration with conversation flow
- Demonstrates complex interaction pattern

### 3. Async Database Operations
**Pattern**: Synchronous Supabase client in async context
**Reason**:
- Supabase Python SDK is primarily synchronous
- Wrapped in async functions for consistency
- Can be replaced with async PostgreSQL driver (asyncpg) if needed

### 4. Event Logging Strategy
**Design**: Separate events table with JSONB
**Reason**:
- Flexible schema for different event types
- Chronological ordering with sequence numbers
- Efficient querying with indexes
- Easy to add new event types without schema changes

### 5. Post-Session Processing
**Pattern**: Fire-and-forget async task
**Reason**:
- Non-blocking for client disconnection
- Ensures summary generation even if client drops
- Uses asyncio.create_task() for background execution

## 🔧 Customization

### Adding New Functions/Tools

1. Add function implementation in `tools.py`:
```python
def my_custom_tool(param1: str, param2: int) -> Dict[str, Any]:
    # Your implementation
    return {"result": "data"}
```

2. Add to `AVAILABLE_FUNCTIONS` dict:
```python
AVAILABLE_FUNCTIONS = {
    "my_custom_tool": my_custom_tool,
    # ... other functions
}
```

3. Add function schema to `FUNCTION_SCHEMAS`:
```python
FUNCTION_SCHEMAS = [
    {
        "name": "my_custom_tool",
        "description": "Description for LLM",
        "parameters": {
            "type": "object",
            "properties": {
                "param1": {"type": "string", "description": "..."},
                "param2": {"type": "integer", "description": "..."}
            },
            "required": ["param1", "param2"]
        }
    },
    # ... other schemas
]
```

### Changing LLM Model

Edit `llm.py`:
```python
self.model = "gpt-4-turbo-preview"  # Change to your preferred model
```

### Adjusting System Prompt

Edit `llm.py`:
```python
self.system_prompt = """Your custom system prompt here..."""
```

## 🐛 Troubleshooting

### WebSocket Connection Fails
- Check if server is running: `curl http://localhost:8000/health`
- Verify firewall settings
- Check browser console for CORS errors

### Database Connection Errors
- Verify SUPABASE_URL and SUPABASE_KEY in `.env`
- Check if Supabase project is active
- Ensure schema is properly created

### LLM Not Responding
- Verify OPENAI_API_KEY is valid
- Check OpenAI API status
- Review server logs for error messages

### Function Calls Not Working
- Ensure function schemas match implementations
- Check function parameters in tools.py
- Review LLM response in server logs

## 📝 API Documentation

### WebSocket Message Format

**Client → Server:**
```json
{
    "type": "message",
    "content": "User message text"
}
```

**Server → Client:**

Token streaming:
```json
{
    "type": "token",
    "content": "partial response text"
}
```

Function call notification:
```json
{
    "type": "function_call",
    "data": {
        "function_name": "get_current_weather",
        "arguments": {"location": "London", "unit": "celsius"}
    }
}
```

Completion signal:
```json
{
    "type": "complete"
}
```

Error message:
```json
{
    "type": "error",
    "content": "Error description"
}
```

## 🔒 Security Considerations

⚠️ **This is a demonstration project. For production use:**

1. **Authentication**: Implement proper user authentication
2. **API Keys**: Use secrets management (AWS Secrets Manager, etc.)
3. **Rate Limiting**: Add rate limiting to prevent abuse
4. **Input Validation**: Strengthen input sanitization
5. **CORS**: Configure proper CORS policies
6. **Database**: Use Row Level Security (RLS) in Supabase
7. **Monitoring**: Add logging and monitoring (Sentry, DataDog, etc.)

## 📄 License

This project is provided as-is for educational and demonstration purposes.

## 🤝 Contributing

Feel free to submit issues, fork the repository, and create pull requests for any improvements.

## 📧 Support

For questions or issues, please open a GitHub issue or contact the development team.

---

**Built with ❤️ for Tecnvi AI Assessment**

*Demonstrating real-time AI backend patterns with WebSockets, LLM streaming, function calling, and robust data persistence.*
