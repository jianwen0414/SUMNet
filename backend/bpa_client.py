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
        
        if not self.workflow_url or not self.auth_token:
            print("Warning: BPA credentials not configured")
    
    def trigger_workflow(self, segment_id: str, workorder_id: str, 
                        risk: str, technician_email: str) -> Dict[str, Any]:
        """
        Trigger SAP BPA workflow instance for leak maintenance
        
        Returns:
            dict: Response containing workflowInstanceId or error details
        """
        if not self.workflow_url or not self.auth_token:
            return {
                'success': False,
                'error': 'BPA not configured',
                'message': 'Missing BPA_WORKFLOW_URL or BPA_AUTH_TOKEN'
            }
        
        headers = {
            'Authorization': f'Bearer {self.auth_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'definitionId': 'Leak_Maintenance_Workflow',
            'context': {
                'segment_id': segment_id,
                'workorder_id': workorder_id,
                'risk': risk,
                'technician_email': technician_email
            }
        }
        
        print(f"\n[BPA] Triggering workflow for workorder {workorder_id}")
        print(f"[BPA] Segment: {segment_id}, Risk: {risk}, Tech: {technician_email}")
        
        try:
            response = requests.post(
                self.workflow_url,
                headers=headers,
                json=payload,
                timeout=10
            )
            
            print(f"[BPA] Response status: {response.status_code}")
            print(f"[BPA] Response body: {response.text}")
            
            if response.status_code in [200, 201]:
                result = response.json()
                workflow_instance_id = result.get('id') or result.get('workflowInstanceId', 'unknown')
                
                return {
                    'success': True,
                    'workflow_instance_id': workflow_instance_id,
                    'status_code': response.status_code,
                    'response': result
                }
            else:
                # Retry once on failure
                print(f"[BPA] First attempt failed, retrying...")
                response_retry = requests.post(
                    self.workflow_url,
                    headers=headers,
                    json=payload,
                    timeout=10
                )
                
                print(f"[BPA] Retry response status: {response_retry.status_code}")
                
                if response_retry.status_code in [200, 201]:
                    result = response_retry.json()
                    workflow_instance_id = result.get('id') or result.get('workflowInstanceId', 'unknown')
                    
                    return {
                        'success': True,
                        'workflow_instance_id': workflow_instance_id,
                        'status_code': response_retry.status_code,
                        'response': result,
                        'retried': True
                    }
                else:
                    return {
                        'success': False,
                        'error': 'BPA API error',
                        'status_code': response_retry.status_code,
                        'response': response_retry.text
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
