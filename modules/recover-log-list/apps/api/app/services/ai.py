from PIL import Image
import io
import os
from typing import Any

class AIService:
    def __init__(self, model_path: str = "yolov8n.pt", confidence: float = 0.25):
        self.model_path = model_path
        self.confidence = confidence
        self.model: Any = None

    def _load_model(self):
        if self.model is None:
            from ultralytics import YOLO

            self.model = YOLO(self.model_path)
        return self.model

    def reload_model(self, model_path: str = None, confidence: float = None):
        """Reload model with new configuration"""
        if model_path and model_path != self.model_path:
            # Verify model exists if it's a file path
            if not model_path.startswith("yolov8") and not os.path.exists(model_path):
                raise FileNotFoundError(f"Model file not found: {model_path}")
            self.model_path = model_path
            self.model = None
        
        if confidence is not None:
            self.confidence = confidence

    def detect_objects(self, image_bytes: bytes) -> list:
        # Convert bytes to PIL Image
        img = Image.open(io.BytesIO(image_bytes))
        
        # Run inference with confidence threshold
        model = self._load_model()
        results = model(img, conf=self.confidence)
        
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                detections.append({
                    "label": model.names[int(box.cls)],
                    "confidence": float(box.conf),
                    "bbox": box.xyxy.tolist()[0]
                })
        return detections

    def remove_background(self, image_bytes: bytes) -> bytes:
        from rembg import remove

        return remove(image_bytes)

ai_service = AIService()
