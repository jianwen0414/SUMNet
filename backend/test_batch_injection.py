"""
Test Script for Batch Injection System
Verifies all components are working correctly before running full demo

Usage:
    python test_batch_injection.py
"""

from dotenv import load_dotenv
load_dotenv()

import requests
import os
import sys
from datetime import datetime

BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:5000')
ASSIGNED_TECHNICIAN = 'jianwen0414@gmail.com'

def print_header(title):
    """Print formatted test header"""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)

def print_result(test_name, success, message=""):
    """Print test result"""
    status = "✓ PASS" if success else "✗ FAIL"
    print(f"{status} | {test_name}")
    if message:
        print(f"       {message}")

def test_backend_connection():
    """Test 1: Backend API connection"""
    print_header("Test 1: Backend Connection")
    try:
        response = requests.get(f'{BACKEND_URL}/health', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_result("Backend reachable", True, f"Service: {data.get('service')}")
            return True
        else:
            print_result("Backend reachable", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        print_result("Backend reachable", False, str(e))
        return False

def test_single_telemetry():
    """Test 2: Single telemetry injection"""
    print_header("Test 2: Single Telemetry Injection")
    
    # Test normal scenario
    normal_data = {
        'sensor_id': 'SENSOR-TEST-001',
        'segment_id': 'SEG-TEST-001',
        'flow_rate': 150.0,
        'pressure': 2.5,  # Normal pressure
        'temperature': 18.0,
        'assigned_to': ASSIGNED_TECHNICIAN
    }
    
    try:
        response = requests.post(
            f'{BACKEND_URL}/ingest-telemetry',
            json=normal_data,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            leak_value = result.get('leak_detected_value', 0)
            if leak_value == 0:
                print_result("Normal scenario", True, f"Correctly detected no leak (value={leak_value})")
            else:
                print_result("Normal scenario", False, f"False positive (value={leak_value})")
        else:
            print_result("Normal scenario", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        print_result("Normal scenario", False, str(e))
        return False
    
    # Test leak scenario
    leak_data = {
        'sensor_id': 'SENSOR-TEST-002',
        'segment_id': 'SEG-TEST-002',
        'flow_rate': 300.0,
        'pressure': 1.5,  # Low pressure - should trigger leak
        'temperature': 30.0,
        'assigned_to': ASSIGNED_TECHNICIAN
    }
    
    try:
        response = requests.post(
            f'{BACKEND_URL}/ingest-telemetry',
            json=leak_data,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            leak_value = result.get('leak_detected_value', 0)
            workorder_id = result.get('workorder_id')
            assigned_to = result.get('assigned_to')
            
            if leak_value == 1:
                print_result("Leak scenario", True, f"Correctly detected leak (value={leak_value})")
            else:
                print_result("Leak scenario", False, f"False negative (value={leak_value})")
                return False
            
            if workorder_id:
                print_result("Work order creation", True, f"WorkOrder: {workorder_id}")
            else:
                print_result("Work order creation", False, "No work order created")
                return False
            
            if assigned_to == ASSIGNED_TECHNICIAN:
                print_result("Technician assignment", True, f"Assigned to: {assigned_to}")
            else:
                print_result("Technician assignment", False, f"Wrong technician: {assigned_to}")
                return False
            
            if result.get('bpa_triggered'):
                bpa_id = result.get('bpa_workflow_id')
                print_result("BPA workflow trigger", True, f"Workflow: {bpa_id}")
            else:
                print_result("BPA workflow trigger", False, "BPA not configured or failed")
                # Don't fail the test - BPA is optional
            
            return True
        else:
            print_result("Leak scenario", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        print_result("Leak scenario", False, str(e))
        return False

def test_batch_script_exists():
    """Test 3: Verify batch script exists"""
    print_header("Test 3: Batch Script Verification")
    
    script_path = os.path.join(os.path.dirname(__file__), 'batch_inject_telemetry.py')
    if os.path.exists(script_path):
        print_result("Script exists", True, script_path)
        
        # Check if script is executable (has proper imports)
        try:
            with open(script_path, 'r') as f:
                content = f.read()
                has_imports = 'import requests' in content and 'from dotenv import load_dotenv' in content
                has_main = 'if __name__ ==' in content
                has_technician = 'jianwen0414@gmail.com' in content
                
                print_result("Script structure", has_imports and has_main, 
                           "Imports and main function found" if has_imports and has_main else "Missing components")
                print_result("Technician hardcoded", has_technician,
                           "jianwen0414@gmail.com found in script" if has_technician else "Technician email not found")
                
                return has_imports and has_main and has_technician
        except Exception as e:
            print_result("Script readable", False, str(e))
            return False
    else:
        print_result("Script exists", False, "File not found")
        return False

def test_environment_config():
    """Test 4: Environment configuration"""
    print_header("Test 4: Environment Configuration")
    
    # Check required environment variables
    required_vars = {
        'BACKEND_URL': BACKEND_URL,
        'LEAK_MODEL_URL': os.getenv('LEAK_MODEL_URL'),
        'HANA_HOST': os.getenv('HANA_HOST'),
        'HANA_USER': os.getenv('HANA_USER'),
        'HANA_PASS': os.getenv('HANA_PASS')
    }
    
    all_configured = True
    for var_name, var_value in required_vars.items():
        if var_value:
            print_result(f"{var_name}", True, "Configured")
        else:
            print_result(f"{var_name}", False, "Not configured")
            all_configured = False
    
    # Check optional BPA configuration
    bpa_configured = bool(os.getenv('BPA_WORKFLOW_URL') and 
                         (os.getenv('BPA_AUTH_TOKEN') or 
                          (os.getenv('BPA_CLIENT_ID') and os.getenv('BPA_CLIENT_SECRET'))))
    
    print_result("BPA Configuration", bpa_configured, 
                "Configured" if bpa_configured else "Not configured (optional)")
    
    return all_configured

def run_all_tests():
    """Run all tests and report results"""
    print("\n" + "=" * 70)
    print("  BATCH INJECTION SYSTEM TEST SUITE")
    print("  SUMNet - Water Leak Detection System")
    print("=" * 70)
    print(f"  Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Backend URL: {BACKEND_URL}")
    print(f"  Target Technician: {ASSIGNED_TECHNICIAN}")
    print("=" * 70)
    
    results = []
    
    # Run tests
    results.append(("Backend Connection", test_backend_connection()))
    results.append(("Environment Config", test_environment_config()))
    results.append(("Batch Script", test_batch_script_exists()))
    results.append(("Telemetry Processing", test_single_telemetry()))
    
    # Summary
    print_header("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status} | {test_name}")
    
    print(f"\nResults: {passed}/{total} tests passed ({passed/total*100:.0f}%)")
    
    if passed == total:
        print("\n✓ All tests passed! Batch injection system is ready.")
        print("\nRun batch injection:")
        print("  python batch_inject_telemetry.py")
        print("\nOr see documentation:")
        print("  BATCH_INJECTION_GUIDE.md")
        print("  QUICK_START.md")
        return 0
    else:
        print("\n✗ Some tests failed. Please review errors above.")
        print("\nCommon fixes:")
        print("  1. Start backend: python app.py")
        print("  2. Check .env configuration")
        print("  3. Verify HANA connection: python test_hana.py")
        return 1

if __name__ == '__main__':
    exit_code = run_all_tests()
    sys.exit(exit_code)
