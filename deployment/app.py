
from flask import Flask, request, jsonify
from flask_cors import CORS
from ultralytics import YOLO
from PIL import Image, UnidentifiedImageError
import io
import json
import os
import logging
import traceback

app = Flask(__name__)

# Max upload size (bytes). Default 10 MB. Override with MAX_CONTENT_LENGTH env var.
try:
    app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_LENGTH', 10 * 1024 * 1024))
except ValueError:
    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

# CORS: allow all by default; override with comma-separated ORIGINS env var
cors_origins = os.environ.get('CORS_ORIGINS')
if cors_origins:
    CORS(app, resources={r"/*": {"origins": [o.strip() for o in cors_origins.split(',') if o.strip()]}})
else:
    CORS(app)

# Resolve paths relative to this file by default
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.environ.get('MODEL_PATH', os.path.join(BASE_DIR, 'crop_disease_model.pt'))
CLASS_MAPPING_PATH = os.environ.get('CLASS_MAPPING_PATH', os.path.join(BASE_DIR, 'class_mapping.json'))

# Load model and class mapping safely
model = None
model_load_error = None
try:
    if os.path.exists(MODEL_PATH):
        model = YOLO(MODEL_PATH)
    else:
        model_load_error = f"Model file not found at {MODEL_PATH}"
except Exception as e:
    model_load_error = str(e)

class_mapping = {}
class_mapping_loaded = False
class_mapping_error = None
try:
    if os.path.exists(CLASS_MAPPING_PATH):
        with open(CLASS_MAPPING_PATH, 'r', encoding='utf-8') as f:
            class_mapping = json.load(f)
            class_mapping_loaded = True
    else:
        class_mapping_error = f"Class mapping file not found at {CLASS_MAPPING_PATH}"
except Exception as e:
    class_mapping_error = str(e)

@app.route('/', methods=['GET'])
def root():
    return jsonify({
        'service': 'Crop Disease Detection API',
        'endpoints': {
            'predict': '/predict (POST: multipart/form-data with file=<image>)',
            'health': '/health (GET)'
        }
    })

@app.route('/predict', methods=['POST'])
def predict():
    try:
        if model is None:
            return jsonify({'error': 'Model not loaded', 'details': model_load_error}), 503

        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Read and validate image
        image_data = file.read()
        if not image_data:
            return jsonify({'error': 'Empty file'}), 400
        try:
            image = Image.open(io.BytesIO(image_data))
            # Ensure 3-channel RGB for model compatibility
            if image.mode != 'RGB':
                image = image.convert('RGB')
        except UnidentifiedImageError:
            return jsonify({'error': 'Unsupported or corrupted image'}), 400
        
        # Run prediction
        conf_threshold_str = os.environ.get('PREDICT_CONF', '0.5')
        try:
            conf_threshold = float(conf_threshold_str)
        except ValueError:
            conf_threshold = 0.5
        results = model(image, conf=conf_threshold)
        
        predictions = []
        for result in results:
            if result.boxes is not None:
                for box in result.boxes:
                    # Ultralytics Boxes values can be tensors; coerce safely
                    raw_cls = getattr(box, 'cls', None)
                    raw_conf = getattr(box, 'conf', None)
                    try:
                        if hasattr(raw_cls, '__len__') and len(raw_cls) > 0:
                            class_id = int(raw_cls[0])
                        else:
                            class_id = int(raw_cls)
                    except Exception:
                        class_id = -1
                    try:
                        if hasattr(raw_conf, '__len__') and len(raw_conf) > 0:
                            confidence = float(raw_conf[0])
                        else:
                            confidence = float(raw_conf)
                    except Exception:
                        confidence = 0.0
                    class_name = class_mapping.get(str(class_id), f'Class_{class_id}')
                    
                    predictions.append({
                        'class_id': class_id,
                        'class_name': class_name,
                        'confidence': confidence,
                        'confidence_percent': round(confidence * 100, 2)
                    })
        
        if not predictions:
            return jsonify({
                'predictions': [],
                'message': 'No disease detected - plant appears healthy',
                'status': 'success'
            })
        
        # Sort by confidence
        predictions.sort(key=lambda x: x['confidence'], reverse=True)
        
        return jsonify({
            'predictions': predictions,
            'top_prediction': predictions[0],
            'total_detections': len(predictions),
            'status': 'success'
        })
        
    except Exception as e:
        logging.exception('Prediction failed')
        return jsonify({'error': 'Internal server error', 'details': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy' if model is not None else 'degraded',
        'model_loaded': model is not None,
        'model_path': MODEL_PATH,
        'model_path_exists': os.path.exists(MODEL_PATH),
        'class_mapping_loaded': class_mapping_loaded,
        'class_mapping_path': CLASS_MAPPING_PATH,
        'class_mapping_path_exists': os.path.exists(CLASS_MAPPING_PATH),
        'errors': {
            'model_load_error': model_load_error,
            'class_mapping_error': class_mapping_error
        }
    })


@app.errorhandler(413)
def request_entity_too_large(e):
    return jsonify({'error': 'File too large'}), 413

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
