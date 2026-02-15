"""
Configuration for Michigan Photorealistic OSM Pipeline
"""
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).parent

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
RAW_IMAGES_DIR = DATA_DIR / "raw_images"
SEGMENTED_DIR = DATA_DIR / "segmented"
TEXTURES_DIR = DATA_DIR / "textures"
MODELS_DIR = DATA_DIR / "models"
FINAL_DIR = DATA_DIR / "final"

# Website directory
WEBSITE_DIR = PROJECT_ROOT / "website"

# Create directories if they don't exist
for dir_path in [DATA_DIR, RAW_IMAGES_DIR, SEGMENTED_DIR, 
                 TEXTURES_DIR, MODELS_DIR, FINAL_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Model settings
SEGMENTATION_MODEL = "facebook/mask2former-swin-large-cityscapes-semantic"
DEVICE = "cpu"  # or "mps" for Mac GPU

# Cityscapes class names
CLASS_NAMES = [
    'road', 'sidewalk', 'building', 'wall', 'fence', 'pole',
    'traffic light', 'traffic sign', 'vegetation', 'terrain',
    'sky', 'person', 'rider', 'car', 'truck', 'bus', 'train',
    'motorcycle', 'bicycle'
]