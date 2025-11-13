"""
SAP Build Process Automation (BPA) client
Handles workflow instance creation and management
"""

import os
import requests
import json
from typing import Dict, Any


class BPAClient:
    """Client for SAP Build Process Automation REST API"""
    
    def __init__(self):
        self.workflow_url = os.getenv('BPA_WORKFLOW_URL')
        self.auth_token = os.getenv('BPA_AUTH_TOKEN')
        
        # OAuth credentials (alternative to API token)
        self.client_id = os.getenv('BPA_CLIENT_ID')
        self.client_secret = os.getenv('BPA_CLIENT_SECRET')
        self.oauth_url = os.getenv('BPA_OAUTH_URL')
        
        if not self.workflow_url:
            print("Warning: BPA_WORKFLOW_URL not configured")
        
        if not self.auth_token and not (self.client_id and self.client_secret):
            print("Warning: Neither BPA_AUTH_TOKEN nor OAuth credentials configured")
    
    def _get_oauth_token(self) -> str:
        """Get OAuth access token using client credentials"""
        if not all([self.client_id, self.client_secret, self.oauth_url]):
            return None
        
        try:
            # Correct OAuth token endpoint for SAP BTP
            token_url = f"{self.oauth_url}/oauth/token?grant_type=client_credentials"
            
            response = requests.post(
                token_url,
                auth=(self.client_id, self.client_secret),  # Use HTTP Basic Auth
                headers={'Content-Type': 'application/x-www-form-urlencoded'},
                timeout=10
            )
            
            print(f"[BPA OAuth] Token request status: {response.status_code}")
            
            if response.status_code == 200:
                token_data = response.json()
                return token_data.get('access_token')
            else:
                print(f"[BPA OAuth] Token request failed: {response.text}")
                
        except Exception as e:
            print(f"[BPA] OAuth token fetch failed: {e}")
        
        return None
    
    def trigger_workflow(self, segment_id: str, workorder_id: str, 
                        risk: str, technician_email: str) -> Dict[str, Any]:
        """
        Trigger SAP BPA workflow instance for leak maintenance
        
        Returns:
            dict: Response containing workflowInstanceId or error details
        """
        if not self.workflow_url:
            return {
                'success': False,
                'error': 'BPA not configured',
                'message': 'Missing BPA_WORKFLOW_URL'
            }
        
        # Try OAuth first, then fall back to API key
        auth_token = None
        auth_method = None
        
        if self.client_id and self.client_secret and self.oauth_url:
            print("[BPA] Using OAuth authentication...")
            auth_token = self._get_oauth_token()
            auth_method = 'Bearer'
        elif self.auth_token:
            print("[BPA] Using API Key authentication...")
            auth_token = self.auth_token
            auth_method = 'API-Key'
        
        if not auth_token:
            return {
                'success': False,
                'error': 'Authentication failed',
                'message': 'No valid authentication credentials configured'
            }
        
        # Set headers based on auth method
        if auth_method == 'Bearer':
            headers = {
                'Authorization': f'Bearer {auth_token}',
                'Content-Type': 'application/json'
            }
        else:  # API-Key method
            headers = {
                'API-Key': auth_token,
                'Content-Type': 'application/json'
            }
        
        # Correct payload format per OpenAPI spec
        payload = {
            'definitionId': 'us10.7x8jbp-w32hplhc5.sumnetmaintenanceworkflow1.maintenance_process',
            'context': {
                'segment_id': segment_id,
                'workorder_id': workorder_id,
                'risk': risk,
                'technician_email': technician_email
            }
        }
        
        print(f"\n[BPA] Triggering workflow for workorder {workorder_id}")
        print(f"[BPA] Auth method: {auth_method}")
        print(f"[BPA] Segment: {segment_id}, Risk: {risk}, Tech: {technician_email}")
        print(f"[BPA] URL: {self.workflow_url}")
        print(f"[BPA] Definition ID: {payload['definitionId']}")
        print(f"[BPA] Payload: {json.dumps(payload, indent=2)}")
        
        try:
            response = requests.post(
                self.workflow_url,
                headers=headers,
                json=payload,
                timeout=10
            )
            
            print(f"[BPA] Response status: {response.status_code}")
            print(f"[BPA] Response body: {response.text}")
            
            if response.status_code in [200, 201, 202]:
                try:
                    result = response.json()
                    workflow_instance_id = result.get('id', 'unknown')
                    
                    return {
                        'success': True,
                        'workflow_instance_id': workflow_instance_id,
                        'status_code': response.status_code,
                        'response': result
                    }
                except:
                    return {
                        'success': True,
                        'workflow_instance_id': f"triggered-{response.status_code}",
                        'status_code': response.status_code,
                        'response': {'status': 'triggered'}
                    }
            else:
                return {
                    'success': False,
                    'error': 'BPA API error',
                    'status_code': response.status_code,
                    'response': response.text,
                    'message': f'HTTP {response.status_code}: {response.text[:100]}'
                }
                    
        except requests.exceptions.RequestException as e:
            print(f"[BPA] Request exception: {e}")
            return {
                'success': False,
                'error': 'Network error',
                'message': str(e)
            }
        except Exception as e:
            print(f"[BPA] Unexpected error: {e}")
            return {
                'success': False,
                'error': 'Unexpected error',
                'message': str(e)
            }


# Singleton instance
_bpa_client = None

def get_bpa_client() -> BPAClient:
    """Get or create BPA client singleton"""
    global _bpa_client
    if _bpa_client is None:
        _bpa_client = BPAClient()
    return _bpa_client
