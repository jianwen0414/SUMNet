"""
Image QA Service
Integrates with Leak Detection Image Classification API
"""

import os
import requests

# Configuration
# Use the URL provided in documentation as default
DEFAULT_MODEL_URL = "https://leak-detection-914706911529.us-central1.run.app/predict"
IMAGE_MODEL_URL = os.getenv('IMAGE_MODEL_URL', DEFAULT_MODEL_URL)

def verify_pipe_image(filename: str, image_file) -> dict:
    """
    Verify pipe image using the Leak Detection AI Model
    
    Args:
        filename: Name of uploaded image file
        image_file: File-like object containing the image
    
    Returns:
        dict with leak_detected (bool), confidence (float), result (str), and message (str)
    """
    print(f"[IMAGE QA] Verifying {filename} against model at {IMAGE_MODEL_URL}")
    
    try:
        # Ensure file pointer is at the beginning
        if hasattr(image_file, 'seek'):
            image_file.seek(0)
            
        # Prepare the file for upload
        # Note: We need to read the file content to send it
        files = {'file': (filename, image_file.read(), 'image/jpeg')}
        
        # Call the AI model API
        # Increased timeout to 60s to handle Cloud Run cold starts
        response = requests.post(IMAGE_MODEL_URL, files=files, timeout=60)
        
        # Reset file pointer for subsequent use if needed
        if hasattr(image_file, 'seek'):
            image_file.seek(0)
            
        if response.status_code == 200:
            result = response.json()
            
            # Handle new API format with explicit is_leak flag
            if 'is_leak' in result:
                is_leak = result['is_leak']
                leak_probability = result.get('leak_probability', 0.0)
                no_leak_probability = result.get('no_leak_probability', 0.0)
                
                # Confidence is the probability of the predicted class
                confidence = leak_probability if is_leak else no_leak_probability
            else:
                # Fallback for legacy format
                leak_probability = result.get('leak_probability', 0.0)
                is_leak = leak_probability > 0.5
                confidence = leak_probability if is_leak else (1.0 - leak_probability)
            
            status_code = 'LEAK_DETECTED' if is_leak else 'NO_LEAK'
            message = f"AI Analysis: {confidence*100:.1f}% confidence in {status_code.replace('_', ' ')} result"
            
            return {
                'leak_detected': is_leak,
                'confidence': float(confidence),
                'result': status_code,
                'message': message,
                'raw_probability': leak_probability
            }
        else:
            error_msg = f"Model API returned {response.status_code}: {response.text}"
            print(f"[IMAGE QA] Error: {error_msg}")
            raise Exception(error_msg)
            
    except Exception as e:
        print(f"[IMAGE QA] Exception during verification: {e}")
        # Re-raise to let the caller handle it (or fallback)
        raise e

