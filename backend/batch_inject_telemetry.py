"""
Batch Telemetry Injection Script for SUMNet
Demonstrates real-time leak detection on streaming data with BPA integration

This script injects batches of synthetic telemetry data at configurable intervals,
ensuring leak prediction model runs on all entries and BPA workflows are triggered
for detected leaks. All work orders are assigned to jianwen0414@gmail.com.

Usage:
    python batch_inject_telemetry.py                    # Default: 20 records, 2s interval
    python batch_inject_telemetry.py 50                 # 50 records with default interval
    python batch_inject_telemetry.py 50 1.5             # 50 records, 1.5s interval
    python batch_inject_telemetry.py 50 1.5 0.4         # 50 records, 1.5s interval, 40% leak probability
"""

from dotenv import load_dotenv
load_dotenv()  # Load environment variables

import requests
import random
import time
import os
from datetime import datetime
from typing import Dict, List

# Configuration
BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:5000')
ASSIGNED_TECHNICIAN = 'jianwen0414@gmail.com'  # Fixed technician for all work orders

# Water distribution network segments
SEGMENTS = [
    'SEG-1001', 'SEG-1002', 'SEG-1003', 'SEG-1004', 'SEG-1005',
    'SEG-2001', 'SEG-2002', 'SEG-2003', 'SEG-3001', 'SEG-3002'
]

# Statistics tracking
class BatchStats:
    def __init__(self):
        self.total_sent = 0
        self.leaks_detected = 0
        self.normal_readings = 0
        self.workorders_created = 0
        self.bpa_triggered = 0
        self.errors = 0
        self.workorder_ids = []
        self.bpa_workflow_ids = []
        self.start_time = None
        self.end_time = None
    
    def print_summary(self):
        """Print comprehensive statistics summary"""
        duration = (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else 0
        
        print("\n" + "=" * 70)
        print("BATCH INJECTION SUMMARY")
        print("=" * 70)
        print(f"Duration: {duration:.1f} seconds")
        print(f"Total Records Sent: {self.total_sent}")
        print(f"Successful Predictions: {self.leaks_detected + self.normal_readings}")
        print(f"  ├─ Leaks Detected: {self.leaks_detected} ({self.leaks_detected/max(self.total_sent,1)*100:.1f}%)")
        print(f"  └─ Normal Readings: {self.normal_readings} ({self.normal_readings/max(self.total_sent,1)*100:.1f}%)")
        print(f"Work Orders Created: {self.workorders_created}")
        print(f"BPA Workflows Triggered: {self.bpa_triggered}")
        print(f"Errors: {self.errors}")
        print(f"Assigned Technician: {ASSIGNED_TECHNICIAN}")
        
        if self.workorder_ids:
            print(f"\nWork Order IDs Created:")
            for wo_id in self.workorder_ids[:10]:  # Show first 10
                print(f"  - {wo_id}")
            if len(self.workorder_ids) > 10:
                print(f"  ... and {len(self.workorder_ids) - 10} more")
        
        if self.bpa_workflow_ids:
            print(f"\nBPA Workflow Instances:")
            for wf_id in self.bpa_workflow_ids[:10]:  # Show first 10
                print(f"  - {wf_id}")
            if len(self.bpa_workflow_ids) > 10:
                print(f"  ... and {len(self.bpa_workflow_ids) - 10} more")
        
        print("=" * 70)
        print(f"✓ Batch injection completed successfully!")
        print(f"✓ All leak-detected work orders assigned to: {ASSIGNED_TECHNICIAN}")
        print("=" * 70 + "\n")


def generate_telemetry_data(segment_id: str, leak_scenario: bool = False) -> Dict:
    """
    Generate realistic telemetry data with varied confidence levels
    
    Args:
        segment_id: Water distribution segment identifier
        leak_scenario: If True, generates data indicating a leak
    
    Returns:
        dict: Telemetry data payload
    """
    if leak_scenario:
        # Generate leak scenarios based on actual model behavior
        # Focus on ranges that produce 50-90% probabilities
        scenario_type = random.choices(
            ['severe', 'moderate', 'borderline', 'subtle'],
            weights=[5, 20, 40, 35],  # Heavy weight on borderline/subtle for variety
            k=1
        )[0]
        
        if scenario_type == 'severe':
            # Clear leak - model very confident (95-100%)
            flow_rate = random.uniform(300, 350)  # Very high flow
            pressure = random.uniform(1.0, 1.3)   # Very low pressure
            temperature = random.uniform(32, 35)  # Very high temperature
        elif scenario_type == 'moderate':
            # Moderate leak - model confidence 80-95%
            flow_rate = random.uniform(210, 240)  # High flow
            pressure = random.uniform(1.4, 1.65)  # Moderately low pressure
            temperature = random.uniform(25, 29)  # Elevated temperature
        elif scenario_type == 'borderline':
            # Borderline leak - model confidence 60-80% (sweet spot)
            flow_rate = random.uniform(175, 210)  # Moderately high flow
            pressure = random.uniform(1.7, 1.88)  # Close to threshold
            temperature = random.uniform(22, 25)  # Slightly elevated
        else:  # subtle
            # Subtle leak - model less confident 50-70% (based on 70% example)
            flow_rate = random.uniform(155, 185)  # Slightly elevated flow
            pressure = random.uniform(1.82, 1.96) # Very close to 2.0 threshold
            temperature = random.uniform(20, 23)  # Slightly elevated
    else:
        # Normal operation with some variation
        scenario_type = random.choice(['optimal', 'acceptable'])
        
        if scenario_type == 'optimal':
            # Perfect conditions - model very confident normal (<10% leak probability)
            flow_rate = random.uniform(120, 150)  # Normal flow
            pressure = random.uniform(2.5, 3.5)   # Good pressure
            temperature = random.uniform(15, 19)  # Normal temperature
        else:  # acceptable
            # Acceptable but not perfect - model confidence 10-30% leak probability
            flow_rate = random.uniform(150, 180)  # Higher normal flow
            pressure = random.uniform(2.0, 2.4)   # Lower normal pressure
            temperature = random.uniform(19, 22)  # Slightly higher temperature
    
    return {
        'sensor_id': f'SENSOR-{segment_id}',
        'segment_id': segment_id,
        'flow_rate': round(flow_rate, 2),
        'pressure': round(pressure, 2),
        'temperature': round(temperature, 2),
        'assigned_to': ASSIGNED_TECHNICIAN  # Always assign to specific technician
    }


def send_telemetry(data: Dict, record_num: int, total_records: int, stats: BatchStats) -> bool:
    """
    Send telemetry data to backend and track results
    
    Args:
        data: Telemetry data payload
        record_num: Current record number
        total_records: Total number of records to send
        stats: Statistics tracker
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        response = requests.post(
            f'{BACKEND_URL}/ingest-telemetry',
            json=data,
            timeout=60  # Increased timeout for ML model processing
        )
        
        if response.status_code == 200:
            result = response.json()
            
            # Update statistics
            stats.total_sent += 1
            leak_detected = result.get('leak_detected', False)
            leak_probability = result.get('leak_probability', 0.0)
            
            if leak_detected:
                stats.leaks_detected += 1
            else:
                stats.normal_readings += 1
            
            if result.get('workorder_id'):
                stats.workorders_created += 1
                stats.workorder_ids.append(result.get('workorder_id'))
                
                if result.get('bpa_triggered'):
                    stats.bpa_triggered += 1
                    bpa_wf_id = result.get('bpa_workflow_id')
                    if bpa_wf_id:
                        stats.bpa_workflow_ids.append(bpa_wf_id)
            
            # Display progress
            timestamp = datetime.now().strftime('%H:%M:%S')
            progress = f"[{record_num}/{total_records}]"
            leak_status = "🔴 LEAK" if leak_detected else "🟢 OK"
            probability_pct = f"{leak_probability * 100:.1f}%"
            
            print(f"{progress} {timestamp} | {data['segment_id']} | {leak_status} ({probability_pct})")
            print(f"         Flow: {data['flow_rate']} L/s | Pressure: {data['pressure']} bar | Temp: {data['temperature']} °C")
            print(f"         Risk: {result.get('risk_category')} | Probability: {probability_pct}", end="")
            
            if result.get('workorder_id'):
                print(f" | WorkOrder: {result.get('workorder_id')}", end="")
                if result.get('bpa_triggered'):
                    print(f" | BPA: {result.get('bpa_workflow_id', 'triggered')}", end="")
            
            print()  # New line
            
            return True
            
        else:
            print(f"✗ Error: {response.status_code} - {response.text[:200]}")
            stats.errors += 1
            return False
            
    except requests.exceptions.Timeout:
        print(f"✗ Timeout error: Request took too long (>60s)")
        stats.errors += 1
        return False
    except requests.exceptions.RequestException as e:
        print(f"✗ Network error: {e}")
        stats.errors += 1
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        stats.errors += 1
        return False


def run_batch_injection(num_records: int = 20, interval: float = 2.0, leak_probability: float = 0.35):
    """
    Run batch telemetry injection with real-time processing
    
    Args:
        num_records: Number of telemetry records to inject
        interval: Seconds between each injection (simulates streaming data)
        leak_probability: Probability of generating leak scenario (0.0-1.0)
    """
    stats = BatchStats()
    stats.start_time = datetime.now()
    
    # Print header
    print("\n" + "=" * 70)
    print("SUMNet BATCH TELEMETRY INJECTION")
    print("Real-time Leak Detection with BPA Integration")
    print("=" * 70)
    print(f"Backend URL: {BACKEND_URL}")
    print(f"Total Records: {num_records}")
    print(f"Interval: {interval}s between injections")
    print(f"Leak Probability: {leak_probability * 100}%")
    print(f"Assigned Technician: {ASSIGNED_TECHNICIAN}")
    print(f"Start Time: {stats.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70 + "\n")
    
    # Check backend connectivity
    try:
        health_response = requests.get(f'{BACKEND_URL}/health', timeout=5)
        if health_response.status_code == 200:
            print("✓ Backend connection verified")
            print(f"✓ Service: {health_response.json().get('service')}\n")
        else:
            print(f"⚠ Backend returned status {health_response.status_code}")
    except Exception as e:
        print(f"⚠ Warning: Cannot connect to backend at {BACKEND_URL}")
        print(f"  Error: {e}")
        print("  Continuing anyway...\n")
    
    # Generate and send telemetry records
    for i in range(1, num_records + 1):
        # Randomly select a segment
        segment = random.choice(SEGMENTS)
        
        # Determine if this should be a leak scenario
        is_leak = random.random() < leak_probability
        
        # Generate telemetry data
        telemetry = generate_telemetry_data(segment, leak_scenario=is_leak)
        
        # Send to backend
        send_telemetry(telemetry, i, num_records, stats)
        
        # Wait before next injection (except for last one)
        if i < num_records:
            time.sleep(interval)
    
    stats.end_time = datetime.now()
    
    # Print summary
    stats.print_summary()


def main():
    """Main entry point with command line argument parsing"""
    import sys
    
    # Parse command line arguments
    num_records = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    interval = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    leak_prob = float(sys.argv[3]) if len(sys.argv) > 3 else 0.35
    
    # Validate inputs
    if num_records < 1:
        print("Error: num_records must be at least 1")
        sys.exit(1)
    
    if interval < 0:
        print("Error: interval must be non-negative")
        sys.exit(1)
    
    if not (0.0 <= leak_prob <= 1.0):
        print("Error: leak_probability must be between 0.0 and 1.0")
        sys.exit(1)
    
    # Run batch injection
    try:
        run_batch_injection(num_records, interval, leak_prob)
    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user")
        print("Partial injection completed")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n✗ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
