"""
Database Migration: ALTER LEAK_PROBABILITY to DOUBLE

This script migrates the PREDICTIONS table to store actual ML model probabilities
(0.0 to 1.0) instead of binary values (0 or 1).

Usage:
    python migrate_leak_probability.py
"""

import os
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from hana_utils import get_hana_connection
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def run_migration():
    """Execute the database migration"""
    print("=" * 60)
    print("DATABASE MIGRATION: LEAK_PROBABILITY INTEGER -> DOUBLE")
    print("=" * 60)
    
    try:
        conn = get_hana_connection()
        print("\n✓ Connected to HANA Cloud")
        
        # Read migration SQL
        script_path = backend_dir.parent / 'scripts' / '02_alter_leak_probability.sql'
        with open(script_path, 'r') as f:
            sql_script = f.read()
        
        # Split into individual statements (skip comments)
        statements = []
        for line in sql_script.split(';'):
            line = line.strip()
            if line and not line.startswith('--'):
                statements.append(line)
        
        print(f"\n📋 Found {len(statements)} SQL statements to execute\n")
        
        # Execute each statement
        for i, stmt in enumerate(statements, 1):
            if not stmt.strip():
                continue
                
            print(f"[{i}/{len(statements)}] Executing statement...")
            print(f"  {stmt[:80]}...")
            
            try:
                result = conn.execute_query(stmt)
                if result:
                    print(f"  ✓ Success - {len(result)} rows affected")
                    # If it's the verification query, show the result
                    if 'TABLE_COLUMNS' in stmt:
                        for row in result:
                            print(f"    Column: {row['COLUMN_NAME']}, Type: {row['DATA_TYPE_NAME']}")
                else:
                    print(f"  ✓ Success")
            except Exception as e:
                print(f"  ✗ Error: {e}")
                if 'already exists' in str(e).lower() or 'not found' in str(e).lower():
                    print("  ⚠ Continuing with next statement...")
                else:
                    raise
        
        print("\n" + "=" * 60)
        print("✓ MIGRATION COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print("\nNext steps:")
        print("  1. Restart the Flask backend server")
        print("  2. Clear existing data and re-inject with batch script to get probability values")
        print("  3. New telemetry will now store actual probabilities (0.0-1.0)")
        
    except Exception as e:
        print(f"\n✗ MIGRATION FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    run_migration()
