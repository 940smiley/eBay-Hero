from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import json
from ..paths import SETTINGS_FILE

router = APIRouter(
    prefix="/settings",
    tags=["settings"],
)

class ModelSettings(BaseModel):
    detection_model: str = "yolov8n.pt"
    detection_confidence: float = 0.25
    custom_model_path: Optional[str] = None
    use_custom_model: bool = False

class EbaySettings(BaseModel):
    app_id: str = ""
    cert_id: str = ""
    dev_id: str = ""
    user_token: str = ""
    sandbox_mode: bool = True

class Settings(BaseModel):
    models: ModelSettings = ModelSettings()
    ebay: EbaySettings = EbaySettings()

def load_settings() -> Settings:
    """Load settings from file or return defaults"""
    if SETTINGS_FILE.exists():
        try:
            with SETTINGS_FILE.open('r') as f:
                data = json.load(f)
                return Settings(**data)
        except Exception:
            return Settings()
    return Settings()

def save_settings(settings: Settings):
    """Save settings to file"""
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with SETTINGS_FILE.open('w') as f:
        json.dump(settings.model_dump(), f, indent=2)

@router.get("/", response_model=Settings)
def get_settings():
    """Get current settings"""
    return load_settings()

@router.put("/models")
def update_model_settings(model_settings: ModelSettings):
    """Update AI model settings"""
    try:
        settings = load_settings()
        settings.models = model_settings
        save_settings(settings)
        
        # Update the AI service model
        from ..services.ai import ai_service
        ai_service.reload_model(
            model_path=model_settings.custom_model_path if model_settings.use_custom_model else model_settings.detection_model,
            confidence=model_settings.detection_confidence
        )
        
        return {"message": "Model settings updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/ebay")
def update_ebay_settings(ebay_settings: EbaySettings):
    """Update eBay API settings"""
    try:
        settings = load_settings()
        settings.ebay = ebay_settings
        save_settings(settings)
        return {"message": "eBay settings updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
