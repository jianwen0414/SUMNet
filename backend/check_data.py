"""
Quick data verification script
"""

from dotenv import load_dotenv
load_dotenv()

from hana_utils import get_hana_connection

conn = get_hana_connection()

print("=" * 60)
print("SUMNet Data Summary")
print("=" * 60)

# Count records
telemetry_count = conn.execute_query("SELECT COUNT(*) as count FROM TELEMETRY")
predictions_count = conn.execute_query("SELECT COUNT(*) as count FROM PREDICTIONS")
alerts_count = conn.execute_query("SELECT COUNT(*) as count FROM ALERTS")
workorders_count = conn.execute_query("SELECT COUNT(*) as count FROM WORK_ORDERS")

print(f"\n📊 Total Records:")
print(f"  Telemetry: {telemetry_count[0]['COUNT']}")
print(f"  Predictions: {predictions_count[0]['COUNT']}")
print(f"  Alerts: {alerts_count[0]['COUNT']}")
print(f"  Work Orders: {workorders_count[0]['COUNT']}")

if telemetry_count[0]['COUNT'] == 0:
    print("\n⚠️ WARNING: No data in HANA! Generate test data first.")
    print("\nRun: python simulate_telemetry.py 50 2 0.6")
else:
    print("\n✅ HANA has data - ready for SAC import!")

print("\n" + "=" * 60)
