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
    
    def execute_insert(self, query: str, params: tuple, silent: bool = False) -> bool:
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
            if not silent:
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


def insert_prediction(segment_id: str, leak_probability: float, 
                      risk_category: str, model_version: str = "v1.0") -> str:
    """
    Insert prediction record into HANA
    
    Args:
        segment_id: Pipeline segment identifier
        leak_probability: Probability value from ML model (0.0 to 1.0)
        risk_category: Risk level (High/Low based on threshold)
        model_version: Model version string
    """
    pred_id = f"PRED-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO PREDICTIONS (PRED_ID, SEGMENT_ID, TS, LEAK_PROBABILITY, RISK_CATEGORY, MODEL_VERSION)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    # Store actual probability value (0.0 to 1.0) from ML model
    conn.execute_insert(query, (pred_id, segment_id, timestamp, leak_probability, 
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
        if notes:
            # Update notes, preserve existing START_TS
            query = "UPDATE WORK_ORDERS SET STATUS = ?, NOTES = ? WHERE WORKORDER_ID = ?"
            params = (status, notes, workorder_id)
        else:
            # Start the work order, set START_TS
            query = "UPDATE WORK_ORDERS SET STATUS = ?, START_TS = ? WHERE WORKORDER_ID = ?"
            params = (status, timestamp, workorder_id)
    elif status in ['COMPLETED', 'CLOSED']:
        query = "UPDATE WORK_ORDERS SET STATUS = ?, CLOSED_TS = ?, NOTES = ? WHERE WORKORDER_ID = ?"
        params = (status, timestamp, notes or '', workorder_id)
    else:
        if notes:
            query = "UPDATE WORK_ORDERS SET STATUS = ?, NOTES = ? WHERE WORKORDER_ID = ?"
            params = (status, notes, workorder_id)
        else:
            query = "UPDATE WORK_ORDERS SET STATUS = ? WHERE WORKORDER_ID = ?"
            params = (status, workorder_id)
    
    conn = get_hana_connection()
    conn.execute_insert(query, params)


def get_workorders(assigned_to: Optional[str] = None, status: Optional[str] = None, 
                   sort_by: str = 'leak_probability') -> List[Dict]:
    """
    Retrieve work orders with optional filters and sorting
    
    Args:
        assigned_to: Filter by technician email
        status: Filter by work order status
        sort_by: Sort order - 'leak_probability' (default) or 'created_ts'
    
    Returns:
        List of work orders with leak_probability included
    """
    # Ensure column exists (lazy migration)
    ensure_fix_description_column()

    # Join work orders with predictions to get leak_probability
    query = """
    SELECT 
        wo.WORKORDER_ID,
        wo.SEGMENT_ID,
        wo.ALERT_ID,
        wo.CREATED_TS,
        wo.START_TS,
        wo.CLOSED_TS,
        wo.STATUS,
        wo.ASSIGNED_TO,
        wo.NOTES,
        wo.IMAGE_ID,
        wo.FIX_DESCRIPTION,
        img.IMAGE_URL,
        COALESCE(p.LEAK_PROBABILITY, 0) AS LEAK_PROBABILITY
    FROM WORK_ORDERS wo
    LEFT JOIN ALERTS a ON wo.ALERT_ID = a.ALERT_ID
    LEFT JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
    LEFT JOIN IMAGES img ON wo.IMAGE_ID = img.IMAGE_ID
    WHERE 1=1
    """
    params = []
    
    if assigned_to:
        query += " AND wo.ASSIGNED_TO = ?"
        params.append(assigned_to)
    
    if status:
        query += " AND wo.STATUS = ?"
        params.append(status)
    
    # Add sorting - default to leak_probability DESC, then created_ts DESC
    if sort_by == 'created_ts':
        query += " ORDER BY wo.CREATED_TS DESC"
    else:  # sort_by == 'leak_probability' (default)
        query += " ORDER BY LEAK_PROBABILITY DESC, wo.CREATED_TS DESC"
    
    conn = get_hana_connection()
    return conn.execute_query(query, tuple(params) if params else None)


def ensure_fix_description_column():
    """Ensure FIX_DESCRIPTION column exists in WORK_ORDERS table"""
    query = "ALTER TABLE WORK_ORDERS ADD (FIX_DESCRIPTION NCLOB)"
    conn = get_hana_connection()
    try:
        # Try to add column, suppress error if it fails (likely exists)
        conn.execute_insert(query, (), silent=True)
        print("✓ Added FIX_DESCRIPTION column to WORK_ORDERS")
    except Exception as e:
        # Ignore "duplicate column name" error (code 288 or 308 or similar)
        error_msg = str(e).lower()
        if "288" not in error_msg and "308" not in error_msg and "duplicate column name" not in error_msg and "column name already exists" not in error_msg:
            print(f"Warning: Could not add FIX_DESCRIPTION column: {e}")


def ensure_image_blob_column():
    """Ensure IMAGE_DATA column exists in IMAGES table"""
    query = "ALTER TABLE IMAGES ADD (IMAGE_DATA BLOB)"
    conn = get_hana_connection()
    try:
        conn.execute_insert(query, (), silent=True)
        print("✓ Added IMAGE_DATA column to IMAGES")
    except Exception as e:
        # Ignore duplicate column error
        error_msg = str(e).lower()
        if "288" not in error_msg and "308" not in error_msg and "duplicate column name" not in error_msg and "column name already exists" not in error_msg:
             print(f"Warning: Could not add IMAGE_DATA column: {e}")


def update_workorder_fix_description(workorder_id: str, description: str):
    """Update work order fix description"""
    query = "UPDATE WORK_ORDERS SET FIX_DESCRIPTION = ? WHERE WORKORDER_ID = ?"
    conn = get_hana_connection()
    conn.execute_insert(query, (description, workorder_id))



def insert_image(workorder_id: str, uploaded_by: str, image_url: str, 
                 ai_leak_detected: bool, ai_confidence: float, image_data: bytes = None, image_id: str = None) -> str:
    """Insert image record with AI analysis"""
    # Ensure column exists
    ensure_image_blob_column()

    if not image_id:
        image_id = f"IMG-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO IMAGES (IMAGE_ID, WORKORDER_ID, UPLOADED_BY, UPLOADED_TS, 
                        IMAGE_URL, AI_LEAK_DETECTED, AI_CONFIDENCE, IMAGE_DATA)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    conn.execute_insert(query, (image_id, workorder_id, uploaded_by, timestamp,
                                 image_url, ai_leak_detected, ai_confidence, image_data))
    
    return image_id


def get_image_data(image_id: str) -> bytes:
    """Retrieve image binary data from HANA"""
    # Ensure column exists
    ensure_image_blob_column()
    
    query = "SELECT IMAGE_DATA FROM IMAGES WHERE IMAGE_ID = ?"
    conn = get_hana_connection()
    result = conn.execute_query(query, (image_id,))
    if result and result[0]['IMAGE_DATA']:
        return result[0]['IMAGE_DATA']
    return None


def link_image_to_workorder(workorder_id: str, image_id: str):
    """Link uploaded image to work order"""
    query = "UPDATE WORK_ORDERS SET IMAGE_ID = ? WHERE WORKORDER_ID = ?"
    
    conn = get_hana_connection()
    conn.execute_insert(query, (image_id, workorder_id))


def create_external_requests_table():
    """Create EXTERNAL_REQUESTS table if it doesn't exist"""
    query = """
    CREATE TABLE EXTERNAL_REQUESTS (
        REQUEST_ID NVARCHAR(64) PRIMARY KEY,
        WORKORDER_ID NVARCHAR(64) NOT NULL,
        DEPARTMENT NVARCHAR(64) NOT NULL,
        DESCRIPTION NVARCHAR(2048),
        STATUS NVARCHAR(32) NOT NULL,
        CREATED_TS TIMESTAMP NOT NULL
    )
    """
    conn = get_hana_connection()
    try:
        # Try to create table, suppress error log if it fails (likely exists)
        conn.execute_insert(query, (), silent=True)
        print("✓ Created EXTERNAL_REQUESTS table")
    except Exception as e:
        # Ignore "duplicate table name" error (code 288)
        if "288" not in str(e):
            print(f"Warning: Could not create EXTERNAL_REQUESTS table: {e}")


def insert_external_request(workorder_id: str, department: str, description: str) -> str:
    """Insert external assistance request"""
    # Ensure table exists
    create_external_requests_table()
    
    request_id = f"REQ-{uuid.uuid4().hex[:12].upper()}"
    timestamp = datetime.utcnow()
    
    query = """
    INSERT INTO EXTERNAL_REQUESTS (REQUEST_ID, WORKORDER_ID, DEPARTMENT, DESCRIPTION, STATUS, CREATED_TS)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    
    conn = get_hana_connection()
    conn.execute_insert(query, (request_id, workorder_id, department, description, 'PENDING', timestamp))
    
    return request_id


def get_external_requests(workorder_id: str) -> List[Dict]:
    """Get external requests for a work order"""
    # Ensure table exists
    create_external_requests_table()
    
    query = """
    SELECT * FROM EXTERNAL_REQUESTS WHERE WORKORDER_ID = ? ORDER BY CREATED_TS DESC
    """
    
    conn = get_hana_connection()
    return conn.execute_query(query, (workorder_id,))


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
    
    # Count high risk segments (using RISK_CATEGORY='High')
    high_risk = conn.execute_query(
        "SELECT COUNT(*) as count FROM PREDICTIONS WHERE RISK_CATEGORY = 'High'"
    )
    
    # Get latest high risk alert for popup notifications
    latest_alert = conn.execute_query(
        """
        SELECT TOP 1 
            a.ALERT_ID, 
            a.SEGMENT_ID, 
            a.CREATED_TS,
            p.LEAK_PROBABILITY
        FROM ALERTS a
        JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
        WHERE p.RISK_CATEGORY = 'High'
        ORDER BY a.CREATED_TS DESC
        """
    )
    
    return {
        'open_workorders': open_wo[0]['COUNT'] if open_wo else 0,
        'completed_workorders': completed_wo[0]['COUNT'] if completed_wo else 0,
        'high_risk_segments': high_risk[0]['COUNT'] if high_risk else 0,
        'latest_alert': latest_alert[0] if latest_alert else None
    }


def get_technician_stats(assigned_to: str) -> Dict[str, Any]:
    """
    Get detailed statistics for a specific technician
    
    Args:
        assigned_to: Technician email
    
    Returns:
        Dictionary with status breakdown and other metrics
    """
    conn = get_hana_connection()
    
    # Count by status
    status_counts = conn.execute_query(
        """
        SELECT STATUS, COUNT(*) as COUNT 
        FROM WORK_ORDERS 
        WHERE ASSIGNED_TO = ? 
        GROUP BY STATUS
        """,
        (assigned_to,)
    )
    
    # Initialize all statuses to 0
    stats = {
        'total': 0,
        'pending': 0,
        'in_progress': 0,
        'completed': 0,
        'needs_review': 0,
        'closed': 0
    }
    
    # Populate from query results
    for row in status_counts:
        status = row['STATUS'].lower().replace('-', '_')
        count = row['COUNT']
        stats['total'] += count
        
        if status == 'pending':
            stats['pending'] = count
        elif status == 'in_progress':
            stats['in_progress'] = count
        elif status == 'completed':
            stats['completed'] = count
        elif status == 'needs_review':
            stats['needs_review'] = count
        elif status == 'closed':
            stats['closed'] = count
    
    # Get average completion time for completed work orders
    avg_time = conn.execute_query(
        """
        SELECT AVG(SECONDS_BETWEEN(CREATED_TS, CLOSED_TS)) as AVG_SECONDS
        FROM WORK_ORDERS
        WHERE ASSIGNED_TO = ? AND CLOSED_TS IS NOT NULL
        """,
        (assigned_to,)
    )
    
    avg_seconds = avg_time[0]['AVG_SECONDS'] if avg_time and avg_time[0]['AVG_SECONDS'] else 0
    stats['avg_completion_time_hours'] = round(avg_seconds / 3600, 2) if avg_seconds else 0
    
    # Get high priority work orders (leak_probability >= 0.5)
    high_priority = conn.execute_query(
        """
        SELECT COUNT(*) as COUNT
        FROM WORK_ORDERS wo
        LEFT JOIN ALERTS a ON wo.ALERT_ID = a.ALERT_ID
        LEFT JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
        WHERE wo.ASSIGNED_TO = ? 
          AND wo.STATUS IN ('PENDING', 'IN_PROGRESS')
          AND p.LEAK_PROBABILITY >= 0.5
        """,
        (assigned_to,)
    )
    
    stats['high_priority'] = high_priority[0]['COUNT'] if high_priority else 0
    
    return stats
