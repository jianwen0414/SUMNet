"""
Telemetry Simulator for SUMNet
Generates random sensor data and sends to backend for testing
"""

from dotenv import load_dotenv
load_dotenv()  # Load environment variables

import requests
import random
import time
import os
from datetime import datetime

BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:5000')

# Predefined segments in the water distribution network
SEGMENTS = [
    'SEG-1001', 'SEG-1002', 'SEG-1003', 'SEG-1004', 'SEG-1005',
    'SEG-2001', 'SEG-2002', 'SEG-2003', 'SEG-3001', 'SEG-3002'
]

def generate_telemetry_data(segment_id: str, leak_scenario: bool = False):
    """
    Generate realistic telemetry data
    
    Args:
        segment_id: Water distribution segment identifier
        leak_scenario: If True, generates data indicating a leak
    """
    if leak_scenario:
        # Leak indicators: low pressure, high flow rate, high temperature
        flow_rate = random.uniform(200, 350)  # Higher flow (L/s)
        pressure = random.uniform(1.2, 1.9)  # Lower pressure (bar)
        temperature = random.uniform(25, 35)  # Higher temperature (°C)
    else:
        # Normal operation
        flow_rate = random.uniform(100, 180)  # Normal flow (L/s)
        pressure = random.uniform(2.0, 3.5)   # Normal pressure (bar)
        temperature = random.uniform(15, 22)  # Normal temperature (°C)
    
    return {
        'sensor_id': f'SENSOR-{segment_id}',
        'segment_id': segment_id,
        'flow_rate': round(flow_rate, 2),
        'pressure': round(pressure, 2),
        'temperature': round(temperature, 2)
    }

def send_telemetry(data: dict):
    """Send telemetry data to backend"""
    try:
        response = requests.post(
            f'{BACKEND_URL}/ingest-telemetry',
            json=data,
            timeout=60  # Increased from 10 to 60 seconds
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ [{datetime.now().strftime('%H:%M:%S')}] Segment {data['segment_id']}")
            print(f"  Flow Rate: {data['flow_rate']} L/s, Pressure: {data['pressure']} bar, Temperature: {data['temperature']} °C")
            
            # Display binary classification result
            leak_value = result.get('leak_detected_value', 0)
            leak_status = "LEAK DETECTED (1)" if leak_value == 1 else "No leak (0)"
            print(f"  Prediction: {leak_status} → {result.get('risk_category')} risk")
            
            if result.get('workorder_id'):
                print(f"  ⚠ Work Order Created: {result.get('workorder_id')}")
                if result.get('bpa_triggered'):
                    print(f"  ✓ BPA Workflow Triggered: {result.get('bpa_workflow_id')}")
            print()
            
        else:
            print(f"✗ Error: {response.status_code} - {response.text[:200]}")
            
    except requests.exceptions.Timeout as e:
        print(f"✗ Timeout error: Request took too long (>60s)")
    except requests.exceptions.RequestException as e:
        print(f"✗ Network error: {e}")

def run_simulation(num_readings: int = 10, interval: float = 2.0, leak_probability: float = 0.3):
    """
    Run continuous telemetry simulation
    
    Args:
        num_readings: Number of telemetry readings to generate
        interval: Seconds between readings
        leak_probability: Probability of generating leak scenario (0.0-1.0)
    """
    print("=" * 60)
    print("SUMNet Telemetry Simulator")
    print("=" * 60)
    print(f"Backend URL: {BACKEND_URL}")
    print(f"Generating {num_readings} readings with {interval}s interval")
    print(f"Leak scenario probability: {leak_probability * 100}%")
    print("=" * 60)
    print()
    
    for i in range(num_readings):
        # Randomly select a segment
        segment = random.choice(SEGMENTS)
        
        # Determine if this should be a leak scenario
        is_leak = random.random() < leak_probability
        
        # Generate and send telemetry
        telemetry = generate_telemetry_data(segment, leak_scenario=is_leak)
        send_telemetry(telemetry)
        
        # Wait before next reading (except for last one)
        if i < num_readings - 1:
            time.sleep(interval)
    
    print("=" * 60)
    print("Simulation complete!")
    print("=" * 60)

if __name__ == '__main__':
    import sys
    
    # Parse command line arguments
    num_readings = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    interval = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    leak_prob = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
    
    run_simulation(num_readings, interval, leak_prob)
