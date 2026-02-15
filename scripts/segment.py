"""
Segment clock tower from background in photos
Uses Mask2Former for semantic segmentation
"""
from pathlib import Path
from PIL import Image
import numpy as np
import sys

try:
    from transformers import Mask2FormerImageProcessor, Mask2FormerForUniversalSegmentation
    import torch
except ImportError:
    print("ERROR: Required packages not installed")
    print("Install with: pip install transformers torch pillow")
    sys.exit(1)

# Project paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
RAW_IMAGES_DIR = PROJECT_ROOT / "data" / "raw_images"
SEGMENTED_DIR = PROJECT_ROOT / "data" / "segmented_images"

# Initialize model (will be loaded once)
processor = None
model = None

def load_model():
    """Load Mask2Former model"""
    global processor, model
    
    if processor is None or model is None:
        print("Loading Mask2Former model")
        
        # Using ADE20k trained model (good for buildings/architecture)
        processor = Mask2FormerImageProcessor.from_pretrained(
            "facebook/mask2former-swin-large-ade-semantic"
        )
        model = Mask2FormerForUniversalSegmentation.from_pretrained(
            "facebook/mask2former-swin-large-ade-semantic"
        )
        
        # Move to GPU if available
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model.to(device)
        model.eval()
        
        print(f"✓ Model loaded on {device}")

def segment_image(input_path, output_path):
    """Segment building from background using Mask2Former"""
    print(f"  Processing: {input_path.name}")
    
    # Read input image
    input_img = Image.open(input_path).convert("RGB")
    
    # Prepare image for model
    inputs = processor(images=input_img, return_tensors="pt")
    
    device = next(model.parameters()).device
    inputs = {k: v.to(device) for k, v in inputs.items()}
    
    # Run segmentation
    with torch.no_grad():
        outputs = model(**inputs)
    
    # Post-process to get semantic segmentation map
    predicted_map = processor.post_process_semantic_segmentation(
        outputs, 
        target_sizes=[input_img.size[::-1]]
    )[0]
    
    # Convert to numpy
    seg_map = predicted_map.cpu().numpy()
    
    # Class 1: building,
    building_classes = [1, 25, 96]  # building, tower, monument
    
    # Create mask for building/tower
    mask = np.zeros_like(seg_map, dtype=bool)
    for cls in building_classes:
        mask |= (seg_map == cls)
    
    # Convert to PIL image
    img_array = np.array(input_img)
    
    # Create output with transparency
    output_array = np.concatenate([
        img_array,
        (mask * 255).astype(np.uint8)[..., np.newaxis]
    ], axis=2)
    
    output_img = Image.fromarray(output_array, mode='RGBA')
    
    # Save with transparency
    output_img.save(output_path, "PNG")
    
    size_mb = output_path.stat().st_size / (1024 * 1024)
    pixel_kept = mask.sum() / mask.size * 100
    print(f"    ✓ Saved: {output_path.name} ({size_mb:.2f} MB, {pixel_kept:.1f}% kept)")

def main():
    print("\n" + "="*60)
    print("Clock Tower Image Segmentation (Mask2Former)")
    print("="*60)
    
    # Check input directory
    if not RAW_IMAGES_DIR.exists():
        print(f"\n ERROR: Raw images directory not found: {RAW_IMAGES_DIR}")
        return 1
    
    # Get all clock images
    image_files = sorted(RAW_IMAGES_DIR.glob("clock*.jpeg"))
    image_files.extend(sorted(RAW_IMAGES_DIR.glob("clock*.jpg")))
    
    if not image_files:
        print(f"\n ERROR: No clock images found in {RAW_IMAGES_DIR}")
        print("Expected files like: clock1.jpeg, clock2.jpeg, etc.")
        return 1
    
    print(f"\n✓ Found {len(image_files)} images to process")
    
    # Create output directory
    SEGMENTED_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✓ Output directory: {SEGMENTED_DIR}")
    
    # Load model once
    load_model()
    
    print(f"\n Processing images...\n")
    
    # Process each image
    success_count = 0
    for img_path in image_files:
        try:
            # Create output filename
            output_name = img_path.stem + "_segmented.png"
            output_path = SEGMENTED_DIR / output_name
            
            # Segment the image
            segment_image(img_path, output_path)
            success_count += 1
            
        except Exception as e:
            print(f" Error processing {img_path.name}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"\n{'='*60}")
    print(f"✓ Successfully processed {success_count}/{len(image_files)} images")
    print(f"✓ Segmented images saved to: {SEGMENTED_DIR}")
    print(f"\n Next step: Run projection.py to map textures to 3D model")
    print(f"{'='*60}\n")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())