"""
Test script for AI Assistant
Tests the fixed implementation with proper function calling
"""

from dotenv import load_dotenv
load_dotenv()

from ai_assistant import create_assistant

def test_assistant():
    """Test the AI assistant with a sample query"""
    print("=" * 60)
    print("Testing AI Assistant - Fixed Implementation")
    print("=" * 60)
    
    try:
        # Create assistant
        assistant = create_assistant()
        print("✓ AI Assistant created successfully")
        
        # Test user context
        user_context = {
            'technician_email': 'jianwen0414@gmail.com'
        }
        
        # Test query about weather and work orders
        test_message = "What is going on with the floods in Malaysia? Can I complete all my open work orders within today with that weather?"
        
        print(f"\n[TEST] Sending message: {test_message}")
        print(f"[TEST] User context: {user_context}")
        print("-" * 60)
        
        # Get response
        response = assistant.chat(test_message, user_context)
        
        print("\n[RESPONSE]")
        print(response)
        print("-" * 60)
        print("✓ Test completed successfully!")
        
    except Exception as e:
        print(f"\n✗ Error occurred: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == '__main__':
    success = test_assistant()
    exit(0 if success else 1)
