"""
Create 4-sided texture atlas from segmented tower images
"""
from pathlib import Path
from PIL import Image
import sys

# Project paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
SEGMENTED_DIR = DATA_DIR / "segmented_images"
TEXTURES_DIR = DATA_DIR / "textures"
OUTPUT_TEXTURE = TEXTURES_DIR / "tower_texture_4sides.png"

def load_and_preprocess_images():
    """Load all segmented images"""
    images = sorted(SEGMENTED_DIR.glob("clock*_segmented.png"))
    
    if len(images) < 4:
        print(f"ERROR: Need at least 4 images, found {len(images)}")
        return None
    
    print(f"Found {len(images)} segmented images")
    
    # Load images in original orientation
    loaded = []
    for img_path in images:
        img = Image.open(img_path).convert('RGBA')
        loaded.append((img, img_path.name))
    
    return loaded

def create_4sided_texture(images):
    """
    Create a 2x2 texture layout and rotate 90° for correct orientation
    """
    print("\nCreating 4-sided texture (2x2 layout)...")
    
    # Select 4 images 
    num_images = len(images)
    step = num_images // 4
    
    selected_indices = [0, step, step*2, step*3]
    selected_images = [images[i] for i in selected_indices]
    
    print("Selected images:")
    print(f"  Front:  {selected_images[0][1]} (index {selected_indices[0]})")
    print(f"  Right:  {selected_images[1][1]} (index {selected_indices[1]})")
    print(f"  Back:   {selected_images[2][1]} (index {selected_indices[2]})")
    print(f"  Left:   {selected_images[3][1]} (index {selected_indices[3]})")
    
    # Target size - images are landscape (sideways)
    img_width = 2048
    img_height = 1024
    
    # Resize all images
    resized = []
    for img, name in selected_images:
        img_resized = img.resize((img_width, img_height), Image.Resampling.LANCZOS)
        resized.append(img_resized)
    
    # Create 2x2 grid
    atlas_width = img_width * 2
    atlas_height = img_height * 2
    
    print(f"Grid dimensions: {atlas_width}x{atlas_height}")
    
    atlas = Image.new('RGBA', (atlas_width, atlas_height), (128, 128, 128, 255))
    
    # Layout: [Front][Right]
    #         [Back] [Left]
    atlas.paste(resized[0], (0, 0))                      # Top-left: Front
    atlas.paste(resized[1], (img_width, 0))              # Top-right: Right
    atlas.paste(resized[2], (0, img_height))             # Bottom-left: Back
    atlas.paste(resized[3], (img_width, img_height))     # Bottom-right: Left
    
    # CRITICAL: Rotate entire atlas 90° clockwise so towers stand upright
    atlas_rotated = atlas.rotate(-90, expand=True)
    
    print(f"After rotation: {atlas_rotated.size[0]}x{atlas_rotated.size[1]}")
    print("✓ Texture atlas created and rotated")
    
    return atlas_rotated

def main():
    print("\n" + "="*60)
    print("4-Sided Texture Atlas Creation")
    print("="*60)
    
    if not SEGMENTED_DIR.exists() or not list(SEGMENTED_DIR.glob("*.png")):
        print(f"\n ERROR: No segmented images in {SEGMENTED_DIR}")
        return 1
    
    TEXTURES_DIR.mkdir(parents=True, exist_ok=True)
    
    images = load_and_preprocess_images()
    if images is None:
        return 1
    
    print("\n🎨 Creating 4-sided texture...")
    texture = create_4sided_texture(images)
    
    texture.save(OUTPUT_TEXTURE, "PNG")
    
    size_mb = OUTPUT_TEXTURE.stat().st_size / (1024 * 1024)
    print(f"\n✓ Texture saved: {OUTPUT_TEXTURE}")
    print(f"✓ Size: {texture.size[0]}x{texture.size[1]} ({size_mb:.2f} MB)")
    print(f"\n Next: python scripts/apply_texture_4sides.py")
    print("="*60 + "\n")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())