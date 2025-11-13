"""
HANA Cloud connection test script
"""

from dotenv import load_dotenv
load_dotenv()

from hana_utils import get_hana_connection

print("=" * 60)
print("HANA Cloud Connection Test")
print("=" * 60)

try:
    conn = get_hana_connection()
    
    # Test query
    result = conn.execute_query("SELECT CURRENT_TIMESTAMP AS NOW FROM DUMMY")
    
    if result:
        print(f"\n✅ Connection successful!")
        print(f"Server time: {result[0]['NOW']}")
        
        # Check if tables exist
        tables = conn.execute_query("""
            SELECT TABLE_NAME 
            FROM TABLES 
            WHERE SCHEMA_NAME = CURRENT_SCHEMA
            AND TABLE_NAME IN ('TELEMETRY', 'PREDICTIONS', 'ALERTS', 'WORK_ORDERS', 'IMAGES')
            ORDER BY TABLE_NAME
        """)
        
        print(f"\n📊 Tables found: {len(tables)}")
        for table in tables:
            print(f"  ✓ {table['TABLE_NAME']}")
        
        if len(tables) < 5:
            print("\n⚠ Warning: Not all tables found. Did you run 01_create_tables.sql?")
    else:
        print("❌ Query returned no results")
        
except Exception as e:
    print(f"\n❌ Connection failed: {e}")
