"""
Test Weather API Integration
Tests the weather function and AI assistant with weather queries
"""

from dotenv import load_dotenv
load_dotenv()

from ai_assistant import create_assistant

def test_weather_function():
    """Test the weather function directly"""
    print("=" * 70)
    print("TEST 1: Direct Weather Function Call")
    print("=" * 70)
    
    assistant = create_assistant()
    
    # Test 1: Malaysia general
    print("\n[TEST] Getting weather for Malaysia...")
    weather = assistant.get_weather("Malaysia")
    print(f"\nResult:")
    for key, value in weather.items():
        print(f"  {key}: {value}")
    
    # Test 2: Specific city
    print("\n" + "-" * 70)
    print("[TEST] Getting weather for Kuala Lumpur...")
    weather_kl = assistant.get_weather("Kuala Lumpur")
    print(f"\nResult:")
    for key, value in weather_kl.items():
        print(f"  {key}: {value}")

def test_weather_with_chat():
    """Test the AI assistant with weather + work order queries"""
    print("\n" + "=" * 70)
    print("TEST 2: AI Chat with Weather Integration")
    print("=" * 70)
    
    assistant = create_assistant()
    
    user_context = {
        'technician_email': 'jianwen0414@gmail.com'
    }
    
    # Original query from user
    query = "What is going on with the floods in Malaysia? Can I complete all my open work orders within today with that weather?"
    
    print(f"\n[USER]: {query}")
    print(f"[CONTEXT]: {user_context}")
    print("-" * 70)
    
    try:
        response = assistant.chat(query, user_context)
        print(f"\n[AI RESPONSE]:\n{response}")
        print("-" * 70)
        print("✅ Test completed successfully!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

def test_various_weather_queries():
    """Test different types of weather-related queries"""
    print("\n" + "=" * 70)
    print("TEST 3: Various Weather Queries")
    print("=" * 70)
    
    assistant = create_assistant()
    user_context = {'technician_email': 'jianwen0414@gmail.com'}
    
    queries = [
        "Is it safe to work outside today in Penang?",
        "What's the temperature in Kuala Lumpur?",
        "Should I postpone my outdoor work due to weather?",
        "Check weather conditions for my work location"
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n[QUERY {i}]: {query}")
        print("-" * 70)
        
        try:
            response = assistant.chat(query, user_context)
            print(f"[RESPONSE]: {response[:200]}...")  # First 200 chars
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print()

if __name__ == '__main__':
    print("\n🌤️  WEATHER API INTEGRATION TESTS\n")
    
    # Test 1: Direct function calls
    test_weather_function()
    
    # Test 2: Full AI chat integration
    test_weather_with_chat()
    
    # Test 3: Various queries
    # test_various_weather_queries()  # Uncomment to run
    
    print("\n" + "=" * 70)
    print("ALL TESTS COMPLETED")
    print("=" * 70)
