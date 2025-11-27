
# Crop Disease Detection API

## Setup:
1. Install dependencies: `pip install -r requirements.txt`
2. Place model files in same directory:
   - crop_disease_model.pt
   - class_mapping.json
3. Run: `python app.py`

## API Endpoints:
- POST /predict - Upload image for disease detection
- GET /health - Health check

## Response Format:
{
  "predictions": [
    {
      "class_id": 0,
      "class_name": "American Bollworm on Cotton",
      "confidence": 0.95,
      "confidence_percent": 95.0
    }
  ],
  "top_prediction": {...},
  "status": "success"
}
