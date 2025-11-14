"""
SAP HANA Cloud database utilities for SUMNet
Handles all database connections and operations
"""

import os
from datetime import datetime
from typing import Optional, Dict, List, Any
import uuid

try:
    from hdbcli import dbapi
    HANA_AVAILABLE = True
except ImportError:
    print("Warning: hdbcli not available. Install with: pip install hdbcli")
    HANA_AVAILABLE = False


class HANAConnection:
    """Manages SAP HANA Cloud database connections"""
    
    def __init__(self):
        self.host = os.getenv('HANA_HOST')
        self.port = int(os.getenv('HANA_PORT', '443'))
        self.user = os.getenv('HANA_USER')
        self.password = os.getenv('HANA_PASS')
        self.connection = None
        
    def connect(self):
        """Establish connection to HANA Cloud"""
        if not HANA_AVAILABLE:
            raise Exception("hdbcli not installed. Cannot connect to HANA.")
        
        if not all([self.host, self.user, self.password]):
            raise Exception("Missing HANA credentials in environment variables")
        
        try:
            # Simplified connection for HANA Cloud (works on Windows)
            self.connection = dbapi.connect(
                address=self.host,
                port=self.port,
                user=self.user,
                password=self.password
            )
            print(f"✓ Connected to HANA Cloud at {self.host}")
            return self.connection
        except Exception as e:
            print(f"✗ HANA connection failed: {e}")
            raise
    
    def close(self):
        """Close HANA connection"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """Execute SELECT query and return results as list of dicts"""
        if not self.connection:
            self.connect()
        
        cursor = self.connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            return results
        finally:
            cursor.close()
    
    def execute_insert(self, query: str, params: tuple) -> bool:
        """Execute INSERT/UPDATE query"""
        if not self.connection:
            self.connect()
        
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, params)
            self.connection.commit()
            return True
        except Exception as e:
            self.connection.rollback()
            print(f"Insert/Update failed: {e}")
            raise
        finally:
            cursor.close()


# Singleton instance
_hana_conn = None

def get_hana_connection():
    """Get or create HANA connection singleton"""
    global _hana_conn
    if _hana_conn is None:
        _hana_conn = HANAConnection()
        _hana_conn.connect()
    return _hana_conn


# Data access functions
def insert_telemetry(sensor_id: str, segment_id: str, flow_rate: float, 
                     pressure: float, temperature: float) -> str:
    """Insert telemetry record into HANA"""
    telemetry_id = f"TEL-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO TELEMETRY (TELEMETRY_ID, SENSOR_ID, SEGMENT_ID, TS, FLOW_RATE, PRESSURE, TEMPERATURE)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    conn.execute_insert(query, (telemetry_id, sensor_id, segment_id, timestamp, 
                                 flow_rate, pressure, temperature))
    
    return telemetry_id


def insert_prediction(segment_id: str, leak_detected: int, 
                      risk_category: str, model_version: str = "v1.0") -> str:
    """
    Insert prediction record into HANA
    
    Args:
        segment_id: Pipeline segment identifier
        leak_detected: Binary classification (1 = leak, 0 = no leak)
        risk_category: Risk level (High/Low based on leak_detected)
        model_version: Model version string
    """
    pred_id = f"PRED-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO PREDICTIONS (PRED_ID, SEGMENT_ID, TS, LEAK_PROBABILITY, RISK_CATEGORY, MODEL_VERSION)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    # Store binary value (0 or 1) in LEAK_PROBABILITY column
    conn.execute_insert(query, (pred_id, segment_id, timestamp, leak_detected, 
                                 risk_category, model_version))
    
    return pred_id


def create_alert(segment_id: str, pred_id: str) -> str:
    """Create alert record in HANA"""
    alert_id = f"ALT-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO ALERTS (ALERT_ID, SEGMENT_ID, PRED_ID, CREATED_TS, STATUS, WORKORDER_ID)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    conn.execute_insert(query, (alert_id, segment_id, pred_id, timestamp, 'OPEN', None))
    
    return alert_id


def create_workorder(segment_id: str, alert_id: str, assigned_to: str) -> str:
    """Create work order record in HANA"""
    workorder_id = f"W-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO WORK_ORDERS (WORKORDER_ID, SEGMENT_ID, ALERT_ID, CREATED_TS, STATUS, ASSIGNED_TO)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    conn.execute_insert(query, (workorder_id, segment_id, alert_id, timestamp, 
                                 'PENDING', assigned_to))
    
    return workorder_id


def update_workorder_status(workorder_id: str, status: str, notes: str = None):
    """Update work order status"""
    timestamp = datetime.utcnow()
    
    if status == 'IN_PROGRESS':
        query = "UPDATE WORK_ORDERS SET STATUS = ?, START_TS = ? WHERE WORKORDER_ID = ?"
        params = (status, timestamp, workorder_id)
    elif status in ['COMPLETED', 'CLOSED']:
        query = "UPDATE WORK_ORDERS SET STATUS = ?, CLOSED_TS = ?, NOTES = ? WHERE WORKORDER_ID = ?"
        params = (status, timestamp, notes or '', workorder_id)
    else:
        query = "UPDATE WORK_ORDERS SET STATUS = ? WHERE WORKORDER_ID = ?"
        params = (status, workorder_id)
    
    conn = get_hana_connection()
    conn.execute_insert(query, params)


def get_workorders(assigned_to: Optional[str] = None, status: Optional[str] = None) -> List[Dict]:
    """Retrieve work orders with optional filters"""
    query = "SELECT * FROM WORK_ORDERS WHERE 1=1"
    params = []
    
    if assigned_to:
        query += " AND ASSIGNED_TO = ?"
        params.append(assigned_to)
    
    if status:
        query += " AND STATUS = ?"
        params.append(status)
    
    query += " ORDER BY CREATED_TS DESC"
    
    conn = get_hana_connection()
    return conn.execute_query(query, tuple(params) if params else None)


def insert_image(workorder_id: str, uploaded_by: str, image_url: str, 
                 ai_leak_detected: bool, ai_confidence: float) -> str:
    """Insert image record with AI analysis"""
    image_id = f"IMG-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO IMAGES (IMAGE_ID, WORKORDER_ID, UPLOADED_BY, UPLOADED_TS, 
                        IMAGE_URL, AI_LEAK_DETECTED, AI_CONFIDENCE)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    conn.execute_insert(query, (image_id, workorder_id, uploaded_by, timestamp,
                                 image_url, ai_leak_detected, ai_confidence))
    
    return image_id


def link_image_to_workorder(workorder_id: str, image_id: str):
    """Link uploaded image to work order"""
    query = "UPDATE WORK_ORDERS SET IMAGE_ID = ? WHERE WORKORDER_ID = ?"
    
    conn = get_hana_connection()
    conn.execute_insert(query, (image_id, workorder_id))


def get_summary_stats() -> Dict[str, Any]:
    """Get dashboard summary statistics"""
    conn = get_hana_connection()
    
    # Count open work orders
    open_wo = conn.execute_query(
        "SELECT COUNT(*) as count FROM WORK_ORDERS WHERE STATUS IN ('PENDING', 'IN_PROGRESS')"
    )
    
    # Count completed work orders
    completed_wo = conn.execute_query(
        "SELECT COUNT(*) as count FROM WORK_ORDERS WHERE STATUS = 'COMPLETED'"
    )
    
    # Count high risk alerts (leak detected = 1)
    high_risk = conn.execute_query(
        "SELECT COUNT(*) as count FROM PREDICTIONS WHERE LEAK_PROBABILITY = 1"
    )
    
    return {
        'open_workorders': open_wo[0]['COUNT'] if open_wo else 0,
        'completed_workorders': completed_wo[0]['COUNT'] if completed_wo else 0,
        'high_risk_segments': high_risk[0]['COUNT'] if high_risk else 0
    }
