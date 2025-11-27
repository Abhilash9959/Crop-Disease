from __future__ import annotations

from flask import Flask, request, jsonify
from flask_cors import CORS
from ultralytics import YOLO
from PIL import Image, UnidentifiedImageError
import io
import json
import os
import sys
import logging


# Ensure project root is on sys.path so we can import backend.knowledge_base
PROJECT_ROOT = os.path.dirname(os.path.abspath(os.path.join(__file__, '..')))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

try:
    from backend.knowledge_base import lookup_disease_details  # type: ignore
except Exception:  # fallback if package style import fails
    # Attempt relative file import by path
    kb_path = os.path.join(PROJECT_ROOT, 'backend')
    if kb_path not in sys.path:
        sys.path.insert(0, kb_path)
    from knowledge_base import lookup_disease_details  # type: ignore


app = Flask(__name__)

# CORS: allow all by default; override with CORS_ORIGINS env var
cors_origins = os.environ.get('CORS_ORIGINS')
if cors_origins:
    CORS(app, resources={r"/*": {"origins": [o.strip() for o in cors_origins.split(',') if o.strip()]}})
else:
    CORS(app)


# Resolve model and mapping from deployment folder by default
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEPLOYMENT_DIR = os.path.join(PROJECT_ROOT, 'deployment')
MODEL_PATH = os.environ.get('MODEL_PATH', os.path.join(DEPLOYMENT_DIR, 'crop_disease_model.pt'))
CLASS_MAPPING_PATH = os.environ.get('CLASS_MAPPING_PATH', os.path.join(DEPLOYMENT_DIR, 'class_mapping.json'))


def _merge_knowledge_for_labels(labels: list[str]) -> dict:
    """Merge knowledge entries for multiple labels into a single dict.

    Combines symptoms/causes/solutions (unique order-preserving union). If a key
    is missing in some entries, it is skipped. Returns an object compatible with
    the frontend's expectations.
    """
    merged: dict[str, list] = {
        'symptoms': [],
        'causes': [],
        'solutions': [],
    }

    seen = {
        'symptoms': set(),
        'causes': set(),
        'solutions': set(),
    }

    for label in labels:
        kb = lookup_disease_details(label)
        for key in ('symptoms', 'causes', 'solutions'):
            values = kb.get(key, []) if isinstance(kb, dict) else []
            if isinstance(values, list):
                for v in values:
                    if isinstance(v, str) and v not in seen[key]:
                        seen[key].add(v)
                        merged[key].append(v)

    return merged


# Load model and class mapping
model = None
model_load_error = None
print(f"[Backend] Loading model from {MODEL_PATH}...")
try:
    if os.path.exists(MODEL_PATH):
        model = YOLO(MODEL_PATH)
        print("[Backend] Model loaded successfully!")
    else:
        model_load_error = f"Model file not found at {MODEL_PATH}"
        print(f"[Backend] ERROR: {model_load_error}")
except Exception as e:
    model_load_error = str(e)
    print(f"[Backend] ERROR loading model: {e}")
    logging.exception("Model loading failed")

class_mapping = {}
try:
    if os.path.exists(CLASS_MAPPING_PATH):
        with open(CLASS_MAPPING_PATH, 'r', encoding='utf-8') as f:
            class_mapping = json.load(f)
    else:
        logging.warning("Class mapping not found at %s; will fallback to generic names.", CLASS_MAPPING_PATH)
except Exception as e:
    logging.exception("Failed to load class mapping: %s", e)


@app.route('/', methods=['GET'])
def root():
    return jsonify({
        'service': 'Crop Disease Backend v1',
        'endpoints': {
            'predict': '/predict (POST form-data: file=<image>)',
            'knowledge': '/knowledge (POST JSON: {"class_name": "..."})',
            'health': '/health (GET)'
        }
    })


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy' if model is not None else 'degraded',
        'model_loaded': model is not None,
        'model_path': MODEL_PATH,
        'class_mapping_path': CLASS_MAPPING_PATH
    })


@app.route('/knowledge', methods=['POST'])
def knowledge():
    try:
        payload = request.get_json(silent=True) or {}
        class_name = (payload.get('class_name') or '').strip()
        if not class_name:
            return jsonify({'error': 'class_name required'}), 400
        details = lookup_disease_details(class_name)
        return jsonify({'class_name': class_name, 'knowledge': details})
    except Exception as e:
        logging.exception('Knowledge lookup failed')
        return jsonify({'error': 'Internal server error', 'details': str(e)}), 500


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

        image_data = file.read()
        if not image_data:
            return jsonify({'error': 'Empty file'}), 400

        try:
            image = Image.open(io.BytesIO(image_data))
            if image.mode != 'RGB':
                image = image.convert('RGB')
        except UnidentifiedImageError:
            return jsonify({'error': 'Unsupported or corrupted image'}), 400

        conf_threshold = 0.5
        try:
            conf_threshold = float(os.environ.get('PREDICT_CONF', '0.5'))
        except ValueError:
            pass

        results = model(image, conf=conf_threshold)

        predictions = []
        for result in results:
            if getattr(result, 'boxes', None) is not None:
                for box in result.boxes:
                    raw_cls = getattr(box, 'cls', None)
                    raw_conf = getattr(box, 'conf', None)
                    try:
                        class_id = int(raw_cls[0] if hasattr(raw_cls, '__len__') and len(raw_cls) > 0 else raw_cls)
                    except Exception:
                        class_id = -1
                    try:
                        confidence = float(raw_conf[0] if hasattr(raw_conf, '__len__') and len(raw_conf) > 0 else raw_conf)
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
            # No detections at all: merge healthy knowledge for all configured healthy labels
            default_healthy_csv = os.environ.get('DEFAULT_HEALTHY_LABEL', 'healthy cotton,healthy wheat,healthy maize')
            healthy_list = [s.strip() for s in default_healthy_csv.split(',') if s.strip()]
            display_name = ', '.join(healthy_list)
            top = {'class_id': -1, 'class_name': display_name, 'confidence': 0.0, 'confidence_percent': 0.0}
            knowledge = _merge_knowledge_for_labels(healthy_list)
            return jsonify({
                'predictions': [],
                'top_prediction': top,
                'knowledge': knowledge,
                'message': 'No disease detected - plant appears healthy',
                'status': 'success'
            })

        predictions.sort(key=lambda x: x['confidence'], reverse=True)
        top = predictions[0]

        # Determine healthy outcome: either explicit healthy class or low-confidence detections
        healthy_labels = {
            'healthy maize',
            'healthy wheat',
            'healthy cotton',
            'sugarcane healthy',
            'healthy',
        }
        # Allow adding more via env HEALTHY_LABELS="healthy leaf,healthy crop"
        extra = os.environ.get('HEALTHY_LABELS', '')
        if extra:
            healthy_labels.update({s.strip().lower() for s in extra.split(',') if s.strip()})
        top_min_conf_str = os.environ.get('TOP_MIN_CONF', '0.60')
        try:
            top_min_conf = float(top_min_conf_str)
        except ValueError:
            top_min_conf = 0.60

        top_name_norm = (top.get('class_name') or '').strip().lower()
        is_explicit_healthy = top_name_norm in healthy_labels
        is_low_conf = float(top.get('confidence') or 0.0) < top_min_conf

        # Fetch knowledge for the top class name. If not found, try mapped healthy labels.
        knowledge = lookup_disease_details(top['class_name'])
        if not knowledge or not isinstance(knowledge, dict) or (not knowledge.get('symptoms') and not knowledge.get('solutions')):
            # Try a direct healthy mapping when label contains the word healthy
            if 'healthy' in top_name_norm:
                # choose the most specific healthy label in our set if present
                if 'cotton' in top_name_norm:
                    knowledge = lookup_disease_details('healthy cotton')
                elif 'maize' in top_name_norm or 'corn' in top_name_norm:
                    knowledge = lookup_disease_details('healthy maize')
                elif 'wheat' in top_name_norm:
                    knowledge = lookup_disease_details('healthy wheat')
                else:
                    # fallback: merge default healthy labels
                    default_healthy_csv = os.environ.get('DEFAULT_HEALTHY_LABEL', 'healthy cotton,healthy wheat,healthy maize')
                    healthy_list = [s.strip() for s in default_healthy_csv.split(',') if s.strip()]
                    knowledge = _merge_knowledge_for_labels(healthy_list)

        if is_explicit_healthy or is_low_conf:
            # Treat as healthy: do not surface detections
            return jsonify({
                'predictions': [],
                'top_prediction': top,
                'knowledge': knowledge,
                'message': 'No disease detected - plant appears healthy',
                'status': 'success'
            })

        return jsonify({
            'predictions': predictions,
            'top_prediction': top,
            'knowledge': knowledge,
            'status': 'success'
        })

    except Exception as e:
        logging.exception('Prediction failed')
        return jsonify({'error': 'Internal server error', 'details': str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5001'))
    print(f"[Backend] Starting server on http://0.0.0.0:{port}")
    print(f"[Backend] Model status: {'Loaded' if model else 'Not loaded'}")
    if model_load_error:
        print(f"[Backend] Model error: {model_load_error}")
    app.run(host='0.0.0.0', port=port, debug=False)


