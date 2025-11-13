"""
SAP Build Process Automation (BPA) Test Script
Verifies connectivity and workflow triggering
"""

import os
import sys
from bpa_client import get_bpa_client

def test_bpa_connection():
    """Test BPA API connectivity and workflow triggering"""
    
    print("=" * 60)
    print("SAP BPA Connectivity Test")
    print("=" * 60)
    
    # Check environment variables
    workflow_url = os.getenv('BPA_WORKFLOW_URL')
    auth_token = os.getenv('BPA_AUTH_TOKEN')
    
    print(f"\nBPA Workflow URL: {workflow_url or 'NOT SET'}")
    print(f"BPA Auth Token: {'SET' if auth_token else 'NOT SET'}")
    print()
    
    if not workflow_url or not auth_token:
        print("❌ ERROR: BPA credentials not configured")
        print("\nPlease set the following environment variables:")
        print("  - BPA_WORKFLOW_URL")
        print("  - BPA_AUTH_TOKEN")
        return False
    
    # Test workflow trigger
    print("Testing workflow trigger...")
    print("-" * 60)
    
    bpa_client = get_bpa_client()
    
    result = bpa_client.trigger_workflow(
        segment_id='SEG-TEST-001',
        workorder_id='W-TEST123',
        risk='High',
        technician_email='test-tech@utility.com'
    )
    
    print()
    print("Result:")
    print("-" * 60)
    
    if result['success']:
        print("✅ SUCCESS: BPA workflow triggered successfully")
        print(f"\nWorkflow Instance ID: {result.get('workflow_instance_id')}")
        print(f"Status Code: {result.get('status_code')}")
        
        if result.get('retried'):
            print("Note: Success on retry attempt")
        
        return True
    else:
        print("❌ FAILED: BPA workflow trigger failed")
        print(f"\nError: {result.get('error')}")
        print(f"Message: {result.get('message')}")
        
        if result.get('status_code'):
            print(f"Status Code: {result.get('status_code')}")
        if result.get('response'):
            print(f"Response: {result.get('response')}")
        
        return False

if __name__ == '__main__':
    success = test_bpa_connection()
    sys.exit(0 if success else 1)
