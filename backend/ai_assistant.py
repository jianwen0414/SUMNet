"""
AI Assistant for SUMNet Technician Portal
Powered by Google Gemini 2.0 Flash Experimental with Automatic Function Calling

Built using the modern google-genai SDK with best practices from official documentation.
Reference: https://ai.google.dev/gemini-api/docs/function-calling

Key Implementation Details:
- Uses proper function declaration conversion with from_callable()
- Combines function declarations into Tool objects correctly
- Supports multi-tool use: database functions + Google Search
- Follows official patterns for automatic function calling
"""

import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import requests
from google import genai
from google.genai import types
from hana_utils import get_hana_connection

# Configure Gemini
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY not set in environment variables")


class AIAssistant:
    """Intelligent AI assistant for technicians with automatic function calling"""
    
    def __init__(self):
        """Initialize the AI assistant"""
        self.client = genai.Client(api_key=GOOGLE_API_KEY)
        
    # ============================================================================
    # TOOL FUNCTIONS - These are automatically converted to function declarations
    # ============================================================================
    
    def get_work_orders(
        self,
        assigned_to: Optional[str] = None,
        status: Optional[str] = None,
        segment_id: Optional[str] = None,
        min_leak_probability: Optional[float] = None,
        limit: int = 20
    ) -> Dict:
        """Retrieve work orders from the database with optional filtering.
        
        Use this to get work order information for technicians.
        Returns accurate total count even when limiting results displayed.
        
        - When user says "my work orders", use assigned_to with the technician's email from context
        - High priority means leak_probability >= 0.7
        - Very urgent means leak_probability >= 0.8
        - Active work orders have status OPEN or IN_PROGRESS
        
        Args:
            assigned_to: Technician email address (e.g., jianwen0414@gmail.com). 
                Use this when user says "my" or refers to themselves.
            status: Filter by status. Options: OPEN, IN_PROGRESS, COMPLETED, CLOSED.
                For active work, use OPEN or IN_PROGRESS.
            segment_id: Specific pipeline segment ID (e.g., SEG-1001)
            min_leak_probability: Minimum leak probability (0.0 to 1.0).
                For high priority use 0.7, for urgent use 0.8
            limit: Maximum number of results to return in detail (default: 20)
            
        Returns:
            Dictionary with:
            - total_count: Actual total number of matching work orders in database
            - returned_count: Number of work orders returned in response
            - work_orders: List of work order details (limited by limit parameter)
            - has_more: Boolean indicating if there are more results than returned
        """
        print(f"[TOOL] get_work_orders: assigned_to={assigned_to}, status={status}, min_prob={min_leak_probability}")
        
        conn = get_hana_connection()
        
        # Build WHERE clause
        where_conditions = ["1=1"]
        params = []
        
        if assigned_to:
            where_conditions.append("wo.ASSIGNED_TO = ?")
            params.append(assigned_to)
        
        if status:
            where_conditions.append("wo.STATUS = ?")
            params.append(status)
        
        if segment_id:
            where_conditions.append("wo.SEGMENT_ID = ?")
            params.append(segment_id)
        
        if min_leak_probability is not None:
            where_conditions.append("p.LEAK_PROBABILITY >= ?")
            params.append(min_leak_probability)
        
        where_clause = " AND ".join(where_conditions)
        
        # First, get TOTAL count (accurate statistics)
        count_query = f"""
        SELECT COUNT(*) as TOTAL
        FROM WORK_ORDERS wo
        LEFT JOIN ALERTS a ON wo.ALERT_ID = a.ALERT_ID
        LEFT JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
        WHERE {where_clause}
        """
        
        count_result = conn.execute_query(count_query, tuple(params) if params else None)
        total_count = count_result[0]['TOTAL'] if count_result else 0
        
        # Then get limited results for display
        query = f"""
        SELECT 
            wo.WORKORDER_ID, wo.SEGMENT_ID, wo.STATUS, wo.ASSIGNED_TO,
            wo.CREATED_TS, wo.START_TS, wo.CLOSED_TS, wo.NOTES,
            p.LEAK_PROBABILITY, p.RISK_CATEGORY, p.TS as PREDICTION_TS
        FROM WORK_ORDERS wo
        LEFT JOIN ALERTS a ON wo.ALERT_ID = a.ALERT_ID
        LEFT JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
        WHERE {where_clause}
        ORDER BY p.LEAK_PROBABILITY DESC, wo.CREATED_TS DESC
        LIMIT ?
        """
        
        results = conn.execute_query(query, tuple(params + [limit]))
        
        # Format timestamps
        for row in results:
            for key in ['CREATED_TS', 'START_TS', 'CLOSED_TS', 'PREDICTION_TS']:
                if row.get(key):
                    row[key] = row[key].strftime('%Y-%m-%d %H:%M:%S') if hasattr(row[key], 'strftime') else str(row[key])
        
        returned_count = len(results)
        has_more = total_count > returned_count
        
        print(f"[TOOL] get_work_orders: Found {total_count} total, returning {returned_count}")
        if has_more:
            print(f"[TOOL] get_work_orders: Note: {total_count - returned_count} more work orders exist")
        
        return {
            "total_count": total_count,
            "returned_count": returned_count,
            "has_more": has_more,
            "work_orders": results,
            "note": f"Showing top {returned_count} of {total_count} work orders" if has_more else f"Showing all {total_count} work orders"
        }
    
    def get_system_statistics(self, time_range_days: int = 7) -> Dict:
        """Get comprehensive system statistics and analytics.
        
        Use this to analyze overall system health, trends, and performance metrics.
        
        Args:
            time_range_days: Number of days to analyze (default: 7)
            
        Returns:
            Dictionary with statistics including work order counts, leak detection rates,
            average probabilities, and top risk segments
        """
        print(f"[TOOL] get_system_statistics: time_range={time_range_days} days")
        
        conn = get_hana_connection()
        cutoff_date = datetime.now() - timedelta(days=time_range_days)
        
        stats = {}
        
        # Total work orders
        total_wo = conn.execute_query("SELECT COUNT(*) as COUNT FROM WORK_ORDERS")
        stats['total_work_orders'] = total_wo[0]['COUNT'] if total_wo else 0
        
        # Status breakdown
        status_breakdown = conn.execute_query("""
            SELECT STATUS, COUNT(*) as COUNT 
            FROM WORK_ORDERS 
            GROUP BY STATUS
        """)
        stats['status_breakdown'] = {row['STATUS']: row['COUNT'] for row in status_breakdown}
        
        # Leak detection statistics
        leak_stats = conn.execute_query("""
            SELECT 
                COUNT(*) as TOTAL_PREDICTIONS,
                AVG(LEAK_PROBABILITY) as AVG_LEAK_PROB,
                SUM(CASE WHEN LEAK_PROBABILITY >= 0.7 THEN 1 ELSE 0 END) as HIGH_RISK_COUNT,
                MAX(LEAK_PROBABILITY) as MAX_LEAK_PROB
            FROM PREDICTIONS
            WHERE TS >= ?
        """, (cutoff_date,))
        
        if leak_stats:
            stats['predictions'] = {
                'total': leak_stats[0]['TOTAL_PREDICTIONS'],
                'avg_probability': round(leak_stats[0]['AVG_LEAK_PROB'] or 0, 3),
                'high_risk_count': leak_stats[0]['HIGH_RISK_COUNT'],
                'max_probability': round(leak_stats[0]['MAX_LEAK_PROB'] or 0, 3)
            }
        
        # Top risk segments
        segment_stats = conn.execute_query("""
            SELECT 
                SEGMENT_ID, 
                COUNT(*) as ALERT_COUNT,
                AVG(LEAK_PROBABILITY) as AVG_PROB
            FROM PREDICTIONS
            WHERE TS >= ?
            GROUP BY SEGMENT_ID
            ORDER BY AVG_PROB DESC
            LIMIT 5
        """, (cutoff_date,))
        
        stats['top_risk_segments'] = [
            {
                'segment': row['SEGMENT_ID'],
                'alert_count': row['ALERT_COUNT'],
                'avg_probability': round(row['AVG_PROB'], 3)
            }
            for row in segment_stats
        ]
        
        stats['time_range_days'] = time_range_days
        
        print(f"[TOOL] get_system_statistics: Analyzed {stats['predictions'].get('total', 0)} predictions")
        
        return stats
    
    def analyze_segment(self, segment_id: str) -> Dict:
        """Analyze a specific pipeline segment for leak patterns and risk assessment.
        
        Use this to get detailed information about a particular segment.
        
        Args:
            segment_id: Segment ID to analyze (e.g., SEG-1001)
            
        Returns:
            Dictionary with segment analysis including prediction history, work orders,
            and latest telemetry readings
        """
        print(f"[TOOL] analyze_segment: segment={segment_id}")
        
        conn = get_hana_connection()
        
        analysis = {'segment_id': segment_id}
        
        # Prediction history
        predictions = conn.execute_query("""
            SELECT TS, LEAK_PROBABILITY, RISK_CATEGORY
            FROM PREDICTIONS
            WHERE SEGMENT_ID = ?
            ORDER BY TS DESC
            LIMIT 20
        """, (segment_id,))
        
        analysis['recent_predictions'] = len(predictions)
        
        if predictions:
            probs = [p['LEAK_PROBABILITY'] for p in predictions]
            analysis['avg_leak_probability'] = round(sum(probs) / len(probs), 3)
            analysis['max_leak_probability'] = round(max(probs), 3)
            analysis['high_risk_percentage'] = round(sum(1 for p in probs if p >= 0.7) / len(probs) * 100, 1)
        
        # Work order count
        wo_count = conn.execute_query("""
            SELECT COUNT(*) as COUNT FROM WORK_ORDERS WHERE SEGMENT_ID = ?
        """, (segment_id,))
        analysis['total_work_orders'] = wo_count[0]['COUNT'] if wo_count else 0
        
        # Latest telemetry
        telemetry = conn.execute_query("""
            SELECT FLOW_RATE, PRESSURE, TEMPERATURE, TS
            FROM TELEMETRY
            WHERE SEGMENT_ID = ?
            ORDER BY TS DESC
            LIMIT 1
        """, (segment_id,))
        
        if telemetry:
            analysis['latest_readings'] = {
                'flow_rate': telemetry[0]['FLOW_RATE'],
                'pressure': telemetry[0]['PRESSURE'],
                'temperature': telemetry[0]['TEMPERATURE'],
                'timestamp': telemetry[0]['TS'].strftime('%Y-%m-%d %H:%M:%S')
            }
        
        print(f"[TOOL] analyze_segment: Found {analysis['recent_predictions']} predictions, {analysis['total_work_orders']} work orders")
        
        return analysis
    
    def get_high_priority_alerts(self, threshold: float = 0.7, limit: int = 20) -> Dict:
        """Get urgent work orders that need immediate attention.
        
        Use this to find critical issues that should be addressed first.
        Returns a limited number of work orders but provides accurate total count.
        
        Args:
            threshold: Leak probability threshold (default: 0.7 for high priority)
            limit: Maximum number of work orders to return in detail (default: 20).
                Set to a higher number if user wants to see more results.
            
        Returns:
            Dictionary with:
            - total_count: Actual total number of high priority work orders in database
            - returned_count: Number of work orders returned in the response
            - threshold: The probability threshold used
            - urgent_work_orders: List of work order details (limited by limit parameter)
            - has_more: Boolean indicating if there are more results than returned
        """
        print(f"[TOOL] get_high_priority_alerts: threshold={threshold}, limit={limit}")
        
        conn = get_hana_connection()
        
        # First, get the TOTAL count (accurate statistics)
        total_count_query = """
            SELECT COUNT(*) as TOTAL
            FROM WORK_ORDERS wo
            LEFT JOIN ALERTS a ON wo.ALERT_ID = a.ALERT_ID
            LEFT JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
            WHERE wo.STATUS IN ('OPEN', 'IN_PROGRESS')
              AND p.LEAK_PROBABILITY >= ?
        """
        
        count_result = conn.execute_query(total_count_query, (threshold,))
        total_count = count_result[0]['TOTAL'] if count_result else 0
        
        # Then get the limited results for display
        results = conn.execute_query("""
            SELECT 
                wo.WORKORDER_ID, wo.SEGMENT_ID, wo.STATUS,
                wo.CREATED_TS, p.LEAK_PROBABILITY,
                SECONDS_BETWEEN(wo.CREATED_TS, CURRENT_TIMESTAMP) / 3600.0 as HOURS_ELAPSED
            FROM WORK_ORDERS wo
            LEFT JOIN ALERTS a ON wo.ALERT_ID = a.ALERT_ID
            LEFT JOIN PREDICTIONS p ON a.PRED_ID = p.PRED_ID
            WHERE wo.STATUS IN ('OPEN', 'IN_PROGRESS')
              AND p.LEAK_PROBABILITY >= ?
            ORDER BY p.LEAK_PROBABILITY DESC, wo.CREATED_TS ASC
            LIMIT ?
        """, (threshold, limit))
        
        for row in results:
            row['HOURS_ELAPSED'] = round(row['HOURS_ELAPSED'], 1)
            if row.get('CREATED_TS'):
                row['CREATED_TS'] = row['CREATED_TS'].strftime('%Y-%m-%d %H:%M:%S')
        
        returned_count = len(results)
        has_more = total_count > returned_count
        
        print(f"[TOOL] get_high_priority_alerts: Found {total_count} total, returning {returned_count}")
        if has_more:
            print(f"[TOOL] get_high_priority_alerts: Note: {total_count - returned_count} more high priority work orders exist")
        
        return {
            "total_count": total_count,
            "returned_count": returned_count,
            "threshold": threshold,
            "has_more": has_more,
            "urgent_work_orders": results,
            "note": f"Showing top {returned_count} of {total_count} high priority work orders" if has_more else f"Showing all {total_count} high priority work orders"
        }
    
    def get_weather(self, location: str = "Malaysia") -> Dict:
        """Get current weather conditions and forecast for a location.
        
        Use this to check weather conditions that may affect technician work schedules,
        especially for outdoor pipeline inspections and repairs. Important for safety
        and work planning during floods, storms, or extreme weather.
        
        Args:
            location: City, region, or country name (e.g., "Kuala Lumpur", "Malaysia", 
                "Penang"). For Malaysian locations, you can specify the state or city.
                
        Returns:
            Dictionary with current weather including:
            - temperature: Current temperature in Celsius
            - conditions: Weather description (e.g., "Heavy Rain", "Clear")
            - humidity: Humidity percentage
            - wind_speed: Wind speed in km/h
            - precipitation: Recent rainfall if applicable
            - alerts: Any weather warnings or alerts
            - safety_advisory: Work safety recommendations based on conditions
        """
        print(f"[TOOL] get_weather: location={location}")
        
        weather_api_key = os.getenv('WEATHER_API_KEY')
        weather_api_url = os.getenv('WEATHER_API_URL', 'https://weather.googleapis.com/v1/currentConditions:lookup')
        weather_api_type = os.getenv('WEATHER_API_TYPE', 'google_maps')
        
        if not weather_api_key:
            print("[TOOL] get_weather: No API key found, using mock data")
            return self._get_mock_weather(location)
        
        try:
            if weather_api_type == 'google_maps':
                return self._get_google_maps_weather(location, weather_api_key, weather_api_url)
            else:
                return self._get_openweathermap_weather(location, weather_api_key, weather_api_url)
                
        except Exception as e:
            print(f"[TOOL] get_weather: Exception - {e}")
            return {
                "error": str(e),
                "location": location,
                "note": "Error fetching weather data. Please check API configuration."
            }
    
    def _geocode_location(self, location: str, api_key: str) -> tuple:
        """Convert location name to latitude/longitude using Google Geocoding API"""
        geocoding_url = os.getenv('GEOCODING_API_URL', 'https://maps.googleapis.com/maps/api/geocode/json')
        
        params = {
            'address': location,
            'key': api_key
        }
        
        response = requests.get(geocoding_url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data['status'] == 'OK' and data['results']:
                geo_location = data['results'][0]['geometry']['location']
                formatted_address = data['results'][0]['formatted_address']
                return geo_location['lat'], geo_location['lng'], formatted_address
        
        # Default coordinates for Malaysia if geocoding fails
        print(f"[TOOL] _geocode_location: Geocoding failed, using Malaysia default")
        return 3.1390, 101.6869, "Malaysia"  # Kuala Lumpur coordinates
    
    def _get_google_maps_weather(self, location: str, api_key: str, api_url: str) -> Dict:
        """Get weather from Google Maps Weather API"""
        # Step 1: Geocode the location
        lat, lng, formatted_address = self._geocode_location(location, api_key)
        print(f"[TOOL] get_weather: Geocoded {location} -> {formatted_address} ({lat}, {lng})")
        
        # Step 2: Get weather for coordinates
        params = {
            'key': api_key,
            'location.latitude': lat,
            'location.longitude': lng
        }
        
        response = requests.get(api_url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # Parse Google Maps Weather API response
            temperature = data.get('temperature', {}).get('degrees', 0)
            conditions = data.get('weatherCondition', {}).get('description', {}).get('text', 'Unknown')
            weather_type = data.get('weatherCondition', {}).get('type', 'UNKNOWN')
            humidity = data.get('relativeHumidity', 0)
            wind = data.get('wind', {})
            wind_speed = wind.get('speed', {}).get('value', 0)
            
            # Precipitation data
            precip = data.get('precipitation', {})
            precipitation_mm = precip.get('qpf', {}).get('quantity', 0)
            precip_probability = precip.get('probability', {}).get('percent', 0)
            
            # Check for thunderstorms
            thunderstorm_prob = data.get('thunderstormProbability', 0)
            
            # Determine safety advisory
            safety_advisory = self._get_safety_advisory(
                conditions.lower(),
                temperature,
                wind_speed,
                precipitation_mm,
                thunderstorm_prob
            )
            
            result = {
                "location": formatted_address,
                "latitude": lat,
                "longitude": lng,
                "temperature": round(temperature, 1),
                "conditions": conditions,
                "weather_type": weather_type,
                "humidity": humidity,
                "wind_speed": round(wind_speed, 1),
                "precipitation": precipitation_mm,
                "precipitation_probability": precip_probability,
                "thunderstorm_probability": thunderstorm_prob,
                "safety_advisory": safety_advisory,
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "api_source": "Google Maps Weather API"
            }
            
            print(f"[TOOL] get_weather: {result['location']}, {result['temperature']}°C, {result['conditions']}")
            return result
            
        else:
            print(f"[TOOL] get_weather: API error {response.status_code}")
            print(f"[TOOL] get_weather: Response: {response.text[:200]}")
            return {
                "error": f"Weather API returned status {response.status_code}",
                "location": location,
                "note": "Unable to fetch current weather data",
                "details": response.text[:200]
            }
    
    def _get_openweathermap_weather(self, location: str, api_key: str, api_url: str) -> Dict:
        """Get weather from OpenWeatherMap API (original implementation)"""
        params = {
            'q': location,
            'appid': api_key,
            'units': 'metric'
        }
        
        response = requests.get(api_url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            temperature = data['main']['temp']
            conditions = data['weather'][0]['description'].title()
            humidity = data['main']['humidity']
            wind_speed = data['wind']['speed'] * 3.6
            
            precipitation = 0
            if 'rain' in data:
                precipitation = data['rain'].get('1h', 0)
            elif 'snow' in data:
                precipitation = data['snow'].get('1h', 0)
            
            safety_advisory = self._get_safety_advisory(
                conditions.lower(),
                temperature,
                wind_speed,
                precipitation
            )
            
            result = {
                "location": data['name'],
                "country": data['sys']['country'],
                "temperature": round(temperature, 1),
                "conditions": conditions,
                "humidity": humidity,
                "wind_speed": round(wind_speed, 1),
                "precipitation": precipitation,
                "safety_advisory": safety_advisory,
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "api_source": "OpenWeatherMap"
            }
            
            print(f"[TOOL] get_weather: {result['location']}, {result['temperature']}°C, {result['conditions']}")
            return result
        else:
            print(f"[TOOL] get_weather: API error {response.status_code}")
            return {
                "error": f"Weather API returned status {response.status_code}",
                "location": location,
                "note": "Unable to fetch current weather data"
            }
    
    def _get_mock_weather(self, location: str) -> Dict:
        """Return mock weather data when API is not configured"""
        return {
            "location": location,
            "temperature": 28,
            "conditions": "Partly Cloudy",
            "humidity": 75,
            "wind_speed": 12,
            "precipitation": 0,
            "alerts": [],
            "safety_advisory": "Normal working conditions. Stay hydrated.",
            "note": "This is mock data. Configure WEATHER_API_KEY for real-time weather."
        }
    
    def _get_safety_advisory(self, conditions: str, temp: float, wind_speed: float, precipitation: float, thunderstorm_prob: int = 0) -> str:
        """Generate work safety advisory based on weather conditions"""
        advisories = []
        
        # Check for dangerous conditions
        if thunderstorm_prob > 30 or 'thunder' in conditions or 'storm' in conditions:
            advisories.append("⚠️ DANGER: Thunderstorm risk - Postpone outdoor work immediately")
        elif 'rain' in conditions and precipitation > 10:
            advisories.append("⚠️ WARNING: Heavy rain - Avoid underground work, risk of flooding")
        elif 'rain' in conditions:
            advisories.append("⚠️ CAUTION: Wet conditions - Reduce speed, watch for slippery surfaces")
        
        if 'flood' in conditions:
            advisories.append("🚨 CRITICAL: Flooding conditions - Do not proceed with outdoor work")
        
        if temp > 35:
            advisories.append("🌡️ Heat Advisory: Take frequent breaks, stay hydrated")
        elif temp < 10:
            advisories.append("❄️ Cold Advisory: Dress warmly, watch for hypothermia")
        
        if wind_speed > 40:
            advisories.append("💨 High Wind Warning: Secure equipment, avoid elevated work")
        
        if not advisories:
            advisories.append("✅ Normal working conditions - Follow standard safety protocols")
        
        return " | ".join(advisories)
    
    def chat(self, message: str, user_context: Optional[Dict] = None) -> str:
        """
        Chat with the AI assistant using automatic function calling.
        
        Args:
            message: User's message
            user_context: Context with technician_email, current_workorder, etc.
        
        Returns:
            AI response text
        """
        # Build system instruction with context
        system_instruction = """You are an intelligent AI assistant for SUMNet, a water leak detection system.

Your role is to help water utility technicians by:
- Answering questions about work orders, leak predictions, and system status
- Analyzing trends and patterns in the pipeline data
- Checking weather conditions for work planning and safety
- Providing technical guidance and work prioritization strategies
- Being helpful, professional, and concise

You have access to these tools:
1. **Work Order Management**: Retrieve and filter work orders by status, technician, priority
2. **System Analytics**: Get statistics, trends, and performance metrics
3. **Segment Analysis**: Analyze specific pipeline segments for leak patterns
4. **Priority Alerts**: Find urgent work orders needing immediate attention
5. **Weather Information**: Get current weather and safety advisories for any location

Important guidelines:
- When users ask about "my work orders", use their email from the context
- High priority = leak probability >= 70%
- Very urgent = leak probability >= 80%
- Always check weather when users ask about work feasibility or safety
- For Malaysian locations, you can check specific cities (Kuala Lumpur, Penang, etc.) or use "Malaysia" for general conditions
- Provide specific, actionable information with safety considerations
- Use markdown formatting for clarity

**Statistics Accuracy**:
- All tool responses include ACCURATE total counts from the database
- Functions return limited results (default 20) but always show the true total
- If total_count > returned_count, there are more results than shown
- Always inform users of the true total when it exceeds what's displayed
- Example: "You have 45 high priority work orders. Showing top 20 by priority."

Weather-Related Decisions:
- Use get_weather() when users ask about floods, storms, weather conditions
- Consider weather in work order prioritization and scheduling
- Alert users to dangerous conditions (thunderstorms, floods, extreme heat)
- Suggest postponing outdoor work during severe weather
"""
        
        # Add user context to system instruction
        if user_context:
            system_instruction += "\n\nCurrent Context:\n"
            if user_context.get('technician_email'):
                system_instruction += f"- Technician Email: {user_context['technician_email']}\n"
            if user_context.get('current_workorder'):
                system_instruction += f"- Current Work Order: {user_context['current_workorder']}\n"
        
        # For automatic function calling, pass Python callables directly
        # Reference: https://ai.google.dev/gemini-api/docs/function-calling#automatic-function-calling-python-only
        # NOTE: Google Search grounding does NOT support combination with function calling
        # Only code_execution and URL context can be combined with function calling
        
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[
                # Pass Python callable functions directly for automatic function calling
                self.get_work_orders,
                self.get_system_statistics,
                self.analyze_segment,
                self.get_high_priority_alerts,
                self.get_weather,  # Weather function for real-time conditions
            ],
            temperature=0.7
        )
        
        # Generate content with automatic function calling
        print(f"[AI] User: {message}")
        
        response = self.client.models.generate_content(
            model='gemini-2.5-flash',  # Stable model with full function calling support
            contents=message,
            config=config
        )
        
        print(f"[AI] Response generated: {len(response.text)} characters")
        
        return response.text

    def summarize_request(self, department: str, description: str) -> str:
        """
        Summarize and professionalize an external assistance request.
        
        Args:
            department: The department being requested (e.g., Police, Fire)
            description: The raw description from the technician
            
        Returns:
            A professional, technical summary of the request
        """
        prompt = f"""
        You are an expert utility coordinator. A technician needs assistance from the {department}.
        
        Raw Request: "{description}"
        
        Please rewrite this request to be:
        1. Professional and technical
        2. Clear and concise
        3. Emphasizing safety and urgency if applicable
        4. Formatted as a formal request statement
        
        Return ONLY the rewritten text, no conversational filler.
        """
        
        response = self.client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt
        )
        
        return response.text.strip()


def create_assistant() -> AIAssistant:
    """Factory function to create AI assistant instance"""
    return AIAssistant()
