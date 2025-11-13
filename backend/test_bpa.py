"""
SAP Build Process Automation (BPA) Test Script
Verifies connectivity and workflow triggering
"""

from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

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
    client_id = os.getenv('BPA_CLIENT_ID')
    client_secret = os.getenv('BPA_CLIENT_SECRET')
    oauth_url = os.getenv('BPA_OAUTH_URL')
    
    print(f"\nBPA Workflow URL: {workflow_url or 'NOT SET'}")
    print(f"BPA Client ID: {'SET' if client_id else 'NOT SET'}")
    print(f"BPA Client Secret: {'SET' if client_secret else 'NOT SET'}")
    print(f"BPA OAuth URL: {oauth_url or 'NOT SET'}")
    print()
    
    if not workflow_url:
        print("❌ ERROR: BPA_WORKFLOW_URL not configured")
        return False
    
    if not all([client_id, client_secret, oauth_url]):
        print("❌ ERROR: OAuth credentials not configured")
        print("\nPlease set the following environment variables:")
        print("  - BPA_CLIENT_ID")
        print("  - BPA_CLIENT_SECRET")
        print("  - BPA_OAUTH_URL")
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
        
        if result.get('response'):
            print(f"Response: {result.get('response')}")
        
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
