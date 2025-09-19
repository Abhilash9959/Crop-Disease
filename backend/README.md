# Leaf Insight FastAPI Backend

Run a simple prediction API on port 8000.

## Setup

```bash
python -m venv .venv
# Windows PowerShell
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Test

```bash
curl -F "file=@sample.jpg" http://localhost:8000/predict
```


