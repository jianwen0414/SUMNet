"""
Mock Image QA Service for demonstration
Returns predetermined results based on image filename
TODO: Replace with actual ML model when ready
"""

def verify_pipe_image(filename: str, image_data=None) -> dict:
    """
    Mock image verification - returns predetermined results
    
    Args:
        filename: Name of uploaded image file
        image_data: Image file data (not used in mock, but kept for compatibility)
    
    Returns:
        dict with leak_detected (bool) and confidence (float)
    """
    filename_lower = filename.lower()
    
    # Pipe1.jpg = Leak detected (negative result)
    if 'pipe1' in filename_lower:
        return {
            'leak_detected': True,
            'confidence': 0.95,
            'result': 'LEAK_DETECTED',
            'message': 'Pipe shows signs of leakage (Mock result for Pipe1)'
        }
    
    # Pipe2.jpg = No leak (positive result - fixed)
    elif 'pipe2' in filename_lower:
        return {
            'leak_detected': False,
            'confidence': 0.92,
            'result': 'NO_LEAK',
            'message': 'Pipe appears intact, no leakage detected (Mock result for Pipe2)'
        }
    
    # Default for other images
    else:
        return {
            'leak_detected': False,
            'confidence': 0.85,
            'result': 'NO_LEAK',
            'message': f'Mock verification for {filename}'
        }


def verify_with_ml_model(image_file):
    """
    Placeholder for actual ML model integration
    TODO: Implement real image classification model
    
    Args:
        image_file: File object containing the image
    
    Returns:
        dict with leak_detected and confidence
    """
    # This function is ready for your actual ML model
    # When you have the model ready, replace the implementation here
    
    # Example structure for future integration:
    # import tensorflow as tf
    # model = tf.keras.models.load_model('path/to/model.h5')
    # prediction = model.predict(preprocess_image(image_file))
    # return {
    #     'leak_detected': prediction > 0.5,
    #     'confidence': float(prediction)
    # }
    
    raise NotImplementedError("ML model not yet implemented")
