import os
import json
from typing import AsyncIterator, Dict, Any, List, Optional
from openai import AsyncOpenAI
from dotenv import load_dotenv

from tools import AVAILABLE_FUNCTIONS, FUNCTION_SCHEMAS

# Load environment variables
load_dotenv()


class LLMClient:
    """Async OpenAI client for streaming responses with function calling support"""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY must be set in environment variables")
        
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "gpt-4-turbo-preview"
        self.system_prompt = """You are a helpful AI assistant with access to various tools and functions.
When users ask questions that require real-time data or specific information, use the available functions to provide accurate responses.
Be conversational, helpful, and concise in your responses."""
    
    async def stream_response(
        self,
        messages: List[Dict[str, str]],
        functions_enabled: bool = True
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Stream LLM response with function calling support.
        
        Yields:
            Dictionary with:
                - type: "token", "function_call", "complete", or "error"
                - content: Text content (for tokens)
                - data: Additional data (for function calls)
        """
        try:
            # Prepare messages with system prompt
            full_messages = [
                {"role": "system", "content": self.system_prompt}
            ] + messages
            
            # Create streaming request
            kwargs = {
                "model": self.model,
                "messages": full_messages,
                "stream": True,
                "temperature": 0.7,
            }
            
            if functions_enabled:
                kwargs["tools"] = [
                    {"type": "function", "function": func}
                    for func in FUNCTION_SCHEMAS
                ]
                kwargs["tool_choice"] = "auto"
            
            stream = await self.client.chat.completions.create(**kwargs)
            
            function_call_data = {"name": "", "arguments": ""}
            collecting_function = False
            
            async for chunk in stream:
                if not chunk.choices:
                    continue
                
                delta = chunk.choices[0].delta
                finish_reason = chunk.choices[0].finish_reason
                
                # Handle function call
                if delta.tool_calls:
                    collecting_function = True
                    tool_call = delta.tool_calls[0]
                    
                    if tool_call.function.name:
                        function_call_data["name"] = tool_call.function.name
                    
                    if tool_call.function.arguments:
                        function_call_data["arguments"] += tool_call.function.arguments
                
                # Handle regular content
                elif delta.content:
                    yield {
                        "type": "token",
                        "content": delta.content
                    }
                
                # Handle completion
                if finish_reason == "tool_calls" and collecting_function:
                    # Parse and execute function
                    try:
                        args = json.loads(function_call_data["arguments"])
                        function_name = function_call_data["name"]
                        
                        yield {
                            "type": "function_call",
                            "data": {
                                "function_name": function_name,
                                "arguments": args
                            }
                        }
                        
                        # Execute the function
                        if function_name in AVAILABLE_FUNCTIONS:
                            function_result = AVAILABLE_FUNCTIONS[function_name](**args)
                            
                            yield {
                                "type": "function_result",
                                "data": {
                                    "function_name": function_name,
                                    "result": function_result
                                }
                            }
                            
                            # Continue conversation with function result
                            function_messages = full_messages + [
                                {
                                    "role": "assistant",
                                    "content": None,
                                    "tool_calls": [{
                                        "id": f"call_{function_name}",
                                        "type": "function",
                                        "function": {
                                            "name": function_name,
                                            "arguments": json.dumps(args)
                                        }
                                    }]
                                },
                                {
                                    "role": "tool",
                                    "tool_call_id": f"call_{function_name}",
                                    "content": json.dumps(function_result)
                                }
                            ]
                            
                            # Stream the final response after function call
                            final_stream = await self.client.chat.completions.create(
                                model=self.model,
                                messages=function_messages,
                                stream=True,
                                temperature=0.7,
                            )
                            
                            async for final_chunk in final_stream:
                                if final_chunk.choices and final_chunk.choices[0].delta.content:
                                    yield {
                                        "type": "token",
                                        "content": final_chunk.choices[0].delta.content
                                    }
                    
                    except json.JSONDecodeError as e:
                        yield {
                            "type": "error",
                            "content": f"Error parsing function arguments: {str(e)}"
                        }
                
                elif finish_reason == "stop":
                    yield {
                        "type": "complete"
                    }
        
        except Exception as e:
            yield {
                "type": "error",
                "content": f"Error during LLM streaming: {str(e)}"
            }
    
    async def generate_session_summary(
        self,
        conversation_history: List[Dict[str, str]]
    ) -> str:
        """
        Generate a concise summary of the conversation session.
        Used for post-session processing.
        
        Args:
            conversation_history: List of messages with role and content
        
        Returns:
            Summary text
        """
        try:
            summary_prompt = """Analyze the following conversation and provide a concise summary that includes:
1. Main topics discussed
2. Key information exchanged
3. Any actions taken or functions called
4. Overall sentiment and outcome

Be brief but comprehensive (2-3 sentences max)."""
            
            messages = [
                {"role": "system", "content": summary_prompt}
            ] + conversation_history + [
                {"role": "user", "content": "Please provide a summary of this conversation."}
            ]
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.5,
                max_tokens=200
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            return f"Error generating summary: {str(e)}"
