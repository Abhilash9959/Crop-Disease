from typing import List, Optional

import io
import os
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, models, transforms as T

from knowledge_base import lookup_disease_details, DEFAULT_DETAILS

class AlternativePrediction(BaseModel):
    label: str
    confidence: float


class Prediction(BaseModel):
    disease_name: str
    confidence: float
    symptoms: List[str]
    causes: List[str]
    solutions: List[str]
    predictions: List[AlternativePrediction]


app = FastAPI(title="Leaf Insight Backend", version="0.3.0")


# CORS configuration (dev-friendly). Set ALLOWED_ORIGINS="*" to allow all during development.
_allowed = os.environ.get("ALLOWED_ORIGINS", "").strip()
if _allowed:
    if _allowed == "*":
        _allow_origins = ["*"]
        _allow_credentials = False  # '*' is not allowed with credentials
    else:
        _allow_origins = [o.strip() for o in _allowed.split(",") if o.strip()]
        _allow_credentials = True
else:
    _allow_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost",
        "http://127.0.0.1",
    ]
    _allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "message": "Leaf Insight API is running"}


@app.post("/predict", response_model=Prediction)
async def predict(file: UploadFile = File(...)):
    if file.content_type not in {"image/jpeg", "image/jpg", "image/png", "image/webp"}:
        raise HTTPException(
            status_code=415, detail="Unsupported file type. Please upload a JPG, PNG, or WebP image."
        )

    # Read and preprocess image
    file_bytes = await file.read()
    try:
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read image file")

    # Preprocess for ResNet
    preprocess = T.Compose(
        [
            T.Resize(256),
            T.CenterCrop(MODEL_INPUT_SIZE),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    input_tensor = preprocess(image).unsqueeze(0).to(DEVICE)

    # Run inference
    if MODEL is None or CLASS_NAMES is None:
        raise HTTPException(status_code=500, detail="Model not loaded")

    MODEL.eval()
    with torch.no_grad():
        logits = MODEL(input_tensor)
        probs = F.softmax(logits, dim=1)[0]

    # Top-k
    top_k = min(3, probs.shape[0])
    confs, indices = torch.topk(probs, k=top_k)
    alternatives = [
        {"label": CLASS_NAMES[int(i)], "confidence": float(c)} for c, i in zip(confs.tolist(), indices.tolist())
    ]

    top_index = int(indices[0])
    top_label = CLASS_NAMES[top_index]
    top_conf = float(confs[0])

    # Curated knowledge lookup for richer, consistent messaging
    details = lookup_disease_details(top_label)

    return Prediction(
        disease_name=top_label,
        confidence=top_conf,
        symptoms=details["symptoms"],
        causes=details["causes"],
        solutions=details["solutions"],
        predictions=[AlternativePrediction(**alt) for alt in alternatives],
    )


def create_app() -> FastAPI:
    return app


# ------------------------------
# Model loading / training (PyTorch)
# ------------------------------

MODEL: Optional[nn.Module] = None
CLASS_NAMES: Optional[List[str]] = None
MODEL_INPUT_SIZE = 224
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Default dataset path: ../CropsData/train relative to this file
DEFAULT_TRAIN_DIR = Path(__file__).resolve().parent.parent / "CropsData" / "train"
TRAIN_DIR = Path(os.environ.get("TRAIN_DATA_DIR", str(DEFAULT_TRAIN_DIR))).resolve()
MODELS_DIR = Path(os.environ.get("MODELS_DIR", str(Path(__file__).resolve().parent / "models")))
SAVED_MODEL_PATH = MODELS_DIR / "leaf_model.pt"

DISEASE_DETAILS: dict[str, dict[str, List[str]]] = {}


def ensure_details_for_classes(class_names: List[str]) -> None:
    # No longer populating a local map; knowledge base lookup handles unknowns.
    return


def build_model(num_classes: int) -> nn.Module:
    # Use ResNet18 with ImageNet weights when available
    use_pretrained = os.environ.get("USE_PRETRAINED", "1") not in {"0", "false", "False"}
    weights = None
    if use_pretrained:
        try:
            weights = models.ResNet18_Weights.DEFAULT
        except Exception as exc:
            print(f"[model] Could not resolve pretrained weights, falling back to random init: {exc}")
            weights = None
    model = models.resnet18(weights=weights)
    in_features = model.fc.in_features
    model.fc = nn.Linear(in_features, num_classes)
    return model


def load_or_train_model() -> tuple[nn.Module, List[str]]:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    class_names_path = SAVED_MODEL_PATH.with_suffix(".classes.txt")

    if SAVED_MODEL_PATH.exists() and class_names_path.exists():
        # Load saved model
        with open(class_names_path, "r", encoding="utf-8") as f:
            class_names = [line.strip() for line in f if line.strip()]
        model = build_model(num_classes=len(class_names))
        model.load_state_dict(torch.load(SAVED_MODEL_PATH, map_location="cpu"))
        model.to(DEVICE)
        model.eval()
        return model, class_names

    # Train a lightweight classifier if no saved model exists
    if not TRAIN_DIR.exists():
        raise RuntimeError(f"Training directory not found: {TRAIN_DIR}")

    train_tfms = T.Compose(
        [
            T.Resize(256),
            T.CenterCrop(MODEL_INPUT_SIZE),
            T.RandomHorizontalFlip(),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    dataset = datasets.ImageFolder(root=str(TRAIN_DIR), transform=train_tfms)
    class_names = dataset.classes

    val_ratio = 0.1
    val_size = max(1, int(len(dataset) * val_ratio))
    train_size = len(dataset) - val_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    batch_size = 16
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    model = build_model(num_classes=len(class_names)).to(DEVICE)
    # Freeze all but final layer for speed
    for name, param in model.named_parameters():
        if not name.startswith("fc."):
            param.requires_grad = False

    optimizer = torch.optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3)
    criterion = nn.CrossEntropyLoss()

    epochs = int(os.environ.get("EPOCHS", 1))
    model.train()
    for epoch in range(epochs):
        running_loss = 0.0
        for images, labels in train_loader:
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * images.size(0)
        avg_loss = running_loss / train_size if train_size else 0.0
        print(f"[train] epoch {epoch+1}/{epochs} loss={avg_loss:.4f}")

        # quick validation
        model.eval()
        correct = 0
        total = 0
        with torch.no_grad():
            for images, labels in val_loader:
                images = images.to(DEVICE)
                labels = labels.to(DEVICE)
                outputs = model(images)
                preds = outputs.argmax(dim=1)
                correct += (preds == labels).sum().item()
                total += labels.size(0)
        acc = correct / total if total else 0.0
        print(f"[val]   epoch {epoch+1}/{epochs} acc={acc:.4f}")
        model.train()

    # Save model and class names
    torch.save(model.state_dict(), SAVED_MODEL_PATH)
    with open(class_names_path, "w", encoding="utf-8") as f:
        for name in class_names:
            f.write(name + "\n")

    model.eval()
    return model, class_names


@app.on_event("startup")
def _load_model_on_startup() -> None:
    global MODEL, CLASS_NAMES
    try:
        MODEL, CLASS_NAMES = load_or_train_model()
        ensure_details_for_classes(CLASS_NAMES)
    except Exception as exc:
        # In case of failure, keep None so predict can return a 500
        MODEL = None
        CLASS_NAMES = None
        print(f"[startup] Failed to load/train model: {exc}")


