"""
Simulated tools/functions for LLM function calling demonstration
These represent internal tools the AI can call during conversation
"""
import random
from datetime import datetime
from typing import Dict, Any


def get_current_weather(location: str, unit: str = "celsius") -> Dict[str, Any]:
    """
    Simulated weather API function.
    In a real application, this would call an actual weather API.
    
    Args:
        location: City name or location
        unit: Temperature unit (celsius or fahrenheit)
    
    Returns:
        Dictionary with weather data
    """
    # Simulate API delay and return mock data
    temperatures = {
        "celsius": random.randint(15, 30),
        "fahrenheit": random.randint(59, 86)
    }
    
    conditions = ["sunny", "cloudy", "rainy", "partly cloudy", "clear"]
    
    return {
        "location": location,
        "temperature": temperatures.get(unit, temperatures["celsius"]),
        "unit": unit,
        "condition": random.choice(conditions),
        "humidity": random.randint(40, 80),
        "wind_speed": random.randint(5, 25),
        "timestamp": datetime.now().isoformat()
    }


def search_database(query: str, limit: int = 5) -> Dict[str, Any]:
    """
    Simulated database search function.
    In a real application, this would query a real database.
    
    Args:
        query: Search query string
        limit: Maximum number of results
    
    Returns:
        Dictionary with search results
    """
    # Mock database records
    mock_records = [
        {"id": 1, "title": "Product A", "description": "High-quality product", "price": 99.99},
        {"id": 2, "title": "Product B", "description": "Premium service", "price": 149.99},
        {"id": 3, "title": "Product C", "description": "Budget option", "price": 49.99},
        {"id": 4, "title": "Service D", "description": "Professional support", "price": 199.99},
        {"id": 5, "title": "Package E", "description": "Complete solution", "price": 299.99},
    ]
    
    # Simple keyword matching
    query_lower = query.lower()
    results = [
        record for record in mock_records 
        if query_lower in record["title"].lower() or query_lower in record["description"].lower()
    ]
    
    return {
        "query": query,
        "results": results[:limit],
        "total_found": len(results),
        "timestamp": datetime.now().isoformat()
    }


def calculate_price(base_price: float, quantity: int, discount_percent: float = 0) -> Dict[str, Any]:
    """
    Calculate total price with quantity and optional discount.
    
    Args:
        base_price: Base price per unit
        quantity: Number of units
        discount_percent: Discount percentage (0-100)
    
    Returns:
        Dictionary with price calculation details
    """
    subtotal = base_price * quantity
    discount_amount = (subtotal * discount_percent) / 100
    total = subtotal - discount_amount
    
    return {
        "base_price": base_price,
        "quantity": quantity,
        "subtotal": round(subtotal, 2),
        "discount_percent": discount_percent,
        "discount_amount": round(discount_amount, 2),
        "total": round(total, 2),
        "currency": "USD",
        "timestamp": datetime.now().isoformat()
    }


def get_user_profile(user_id: str) -> Dict[str, Any]:
    """
    Simulated user profile retrieval.
    
    Args:
        user_id: User identifier
    
    Returns:
        Dictionary with user profile data
    """
    # Mock user data
    return {
        "user_id": user_id,
        "name": f"User {user_id[:8]}",
        "email": f"user{user_id[:8]}@example.com",
        "account_type": random.choice(["free", "premium", "enterprise"]),
        "created_at": "2024-01-15T10:30:00Z",
        "preferences": {
            "language": "en",
            "notifications": True,
            "theme": "dark"
        },
        "timestamp": datetime.now().isoformat()
    }


# Function definitions for OpenAI function calling
AVAILABLE_FUNCTIONS = {
    "get_current_weather": get_current_weather,
    "search_database": search_database,
    "calculate_price": calculate_price,
    "get_user_profile": get_user_profile
}


# OpenAI function schemas
FUNCTION_SCHEMAS = [
    {
        "name": "get_current_weather",
        "description": "Get the current weather in a given location. Use this when users ask about weather conditions.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The city and state, e.g. San Francisco, CA"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "The temperature unit to use"
                }
            },
            "required": ["location"]
        }
    },
    {
        "name": "search_database",
        "description": "Search the product/service database for items matching a query. Use this when users ask about products or services.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "calculate_price",
        "description": "Calculate the total price for a product with quantity and discount. Use this for pricing calculations.",
        "parameters": {
            "type": "object",
            "properties": {
                "base_price": {
                    "type": "number",
                    "description": "The base price per unit"
                },
                "quantity": {
                    "type": "integer",
                    "description": "Number of units"
                },
                "discount_percent": {
                    "type": "number",
                    "description": "Discount percentage (0-100)",
                    "default": 0
                }
            },
            "required": ["base_price", "quantity"]
        }
    },
    {
        "name": "get_user_profile",
        "description": "Retrieve user profile information. Use this when users ask about their account or profile.",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "The user's unique identifier"
                }
            },
            "required": ["user_id"]
        }
    }
]
