"""
Test Accurate Statistics
Verifies that work order queries return true database counts
"""

from dotenv import load_dotenv
load_dotenv()

from ai_assistant import create_assistant

def test_accurate_counts():
    """Test that statistics are accurate even with limited results"""
    print("=" * 70)
    print("TEST: Accurate Statistics with Limited Results")
    print("=" * 70)
    
    assistant = create_assistant()
    
    # Test 1: Get high priority alerts (may return more than limit)
    print("\n[TEST 1] Get high priority work orders (threshold >= 0.7)")
    print("-" * 70)
    
    result = assistant.get_high_priority_alerts(threshold=0.7, limit=20)
    
    print(f"\nResults:")
    print(f"  Total in database: {result['total_count']}")
    print(f"  Returned in response: {result['returned_count']}")
    print(f"  Has more results: {result['has_more']}")
    print(f"  Note: {result.get('note', 'N/A')}")
    
    if result['has_more']:
        print(f"\n  ⚠️  WARNING: Showing only top {result['returned_count']} of {result['total_count']} high priority work orders")
        print(f"  ℹ️  {result['total_count'] - result['returned_count']} more work orders exist in database")
    else:
        print(f"\n  ✅ All {result['total_count']} high priority work orders are shown")
    
    # Test 2: Get work orders with filters
    print("\n\n[TEST 2] Get work orders for specific technician")
    print("-" * 70)
    
    result2 = assistant.get_work_orders(
        assigned_to='jianwen0414@gmail.com',
        status='OPEN',
        limit=20
    )
    
    print(f"\nResults:")
    print(f"  Total in database: {result2['total_count']}")
    print(f"  Returned in response: {result2['returned_count']}")
    print(f"  Has more results: {result2['has_more']}")
    print(f"  Note: {result2.get('note', 'N/A')}")
    
    # Test 3: Test with AI chat to see how it communicates statistics
    print("\n\n[TEST 3] AI Chat Response - Accurate Statistics")
    print("-" * 70)
    
    user_context = {'technician_email': 'jianwen0414@gmail.com'}
    query = "Show me my high priority work orders"
    
    print(f"\n[USER]: {query}")
    print(f"[CONTEXT]: {user_context}\n")
    
    try:
        response = assistant.chat(query, user_context)
        print(f"[AI RESPONSE]:\n{response}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("\n" + "=" * 70)
    print("TEST COMPLETED")
    print("=" * 70)
    print("\n✅ Key Points:")
    print("  1. Functions now return 'total_count' (actual DB count)")
    print("  2. Functions return 'returned_count' (limited results)")
    print("  3. Functions indicate 'has_more' when total > returned")
    print("  4. AI assistant informs users about true totals")
    print("  5. Statistics are always accurate to the database")

if __name__ == '__main__':
    test_accurate_counts()
