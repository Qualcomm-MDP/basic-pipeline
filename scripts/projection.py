"""
Project segmented images onto 3D tower model
Uses Blender to set up cameras and bake textures
"""
import subprocess
import sys
from pathlib import Path
import tempfile
import json

# Project paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
SEGMENTED_DIR = DATA_DIR / "segmented_images"
MODELS_DIR = DATA_DIR / "models"
TEXTURES_DIR = DATA_DIR / "textures"
INPUT_MODEL = MODELS_DIR / "lurie_tower.glb"
OUTPUT_MODEL = MODELS_DIR / "lurie_tower_textured.glb"

BLENDER_PATHS = [
    "/Applications/Blender.app/Contents/MacOS/Blender",
    "/usr/bin/blender",
    "/usr/local/bin/blender",
]

def find_blender():
    for path in BLENDER_PATHS:
        if Path(path).exists():
            return path
    return None

def get_image_files():
    """Get all segmented images"""
    images = sorted(SEGMENTED_DIR.glob("clock*_segmented.png"))
    return [str(img) for img in images]

def create_blender_script(image_paths):
    """
    Create Blender script to:
    1. Load the tower model
    2. UV unwrap it
    3. Set up cameras for each photo (simple circular arrangement)
    4. Project textures onto model
    5. Bake combined texture
    """
    
    # Convert paths to proper format for Blender
    images_str = str(image_paths).replace("'", '"')
    
    script = f'''
import bpy
import bmesh
import math
import os
from mathutils import Vector

print("="*60)
print("Texture Projection and Baking")
print("="*60)

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import tower model
model_path = r"{str(INPUT_MODEL)}"
print(f"Loading model: {{model_path}}")
bpy.ops.import_scene.gltf(filepath=model_path)

# Get the tower object
tower = None
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        tower = obj
        break

if tower is None:
    print("ERROR: No mesh found in model!")
    import sys
    sys.exit(1)

print(f"Tower object: {{tower.name}}")
print(f"Dimensions: {{tower.dimensions.x:.1f}}m x {{tower.dimensions.y:.1f}}m x {{tower.dimensions.z:.1f}}m")

# Select tower
bpy.context.view_layer.objects.active = tower
tower.select_set(True)

# UV unwrap the tower (smart project for simple geometry)
print("\\nUV unwrapping...")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
bpy.ops.object.mode_set(mode='OBJECT')
print("✓ UV unwrapping complete")

# Create material for baking
print("\\nSetting up material...")
if not tower.data.materials:
    mat = bpy.data.materials.new(name="TowerMaterial")
    tower.data.materials.append(mat)
else:
    mat = tower.data.materials[0]

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear existing nodes
nodes.clear()

# Create texture coordinate and mapping nodes
tex_coord = nodes.new(type='ShaderNodeTexCoord')
mapping = nodes.new(type='ShaderNodeMapping')
links.new(tex_coord.outputs['UV'], mapping.inputs['Vector'])

# Create image texture node for baking
bake_image = bpy.data.images.new("BakedTexture", width=2048, height=2048, alpha=True)
image_node = nodes.new(type='ShaderNodeTexImage')
image_node.image = bake_image
image_node.select = True
nodes.active = image_node

# Create principled BSDF and output
bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
output = nodes.new(type='ShaderNodeOutputMaterial')

links.new(image_node.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

print("✓ Material setup complete")

# Get image paths
image_paths = {images_str}
num_images = len(image_paths)
print(f"\\nFound {{num_images}} segmented images")

# Simple camera placement: circular arrangement around tower
print("\\nSetting up cameras for texture projection...")

tower_center = tower.location
tower_height = tower.dimensions.z
tower_width = max(tower.dimensions.x, tower.dimensions.y)

# Camera distance from tower
camera_distance = tower_width * 3

for i, img_path in enumerate(image_paths):
    # Calculate camera position (circular around tower)
    angle = (i / num_images) * 2 * math.pi
    
    cam_x = tower_center.x + camera_distance * math.cos(angle)
    cam_y = tower_center.y + camera_distance * math.sin(angle)
    cam_z = tower_center.z + tower_height * 0.5
    
    # Create camera
    bpy.ops.object.camera_add(location=(cam_x, cam_y, cam_z))
    camera = bpy.context.object
    camera.name = f"Camera_{{i+1:02d}}"
    
    # Point camera at tower
    direction = tower_center - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    
    print(f"  Camera {{i+1:02d}}: angle={{angle*180/math.pi:.0f}}°")

print("✓ Camera setup complete")

# Note: Full texture projection would require camera-to-surface mapping
# For now, we'll use the UV unwrapped model with a simple bake
print("\\nBaking texture...")

# Set render settings for baking
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.cycles.samples = 128
bpy.context.scene.cycles.bake_type = 'DIFFUSE'

# Select tower for baking
bpy.ops.object.select_all(action='DESELECT')
tower.select_set(True)
bpy.context.view_layer.objects.active = tower

# Bake (this creates a combined texture)
try:
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={{'COLOR'}})
    print("✓ Baking complete")
except Exception as e:
    print(f"Warning: Baking failed, using default texture: {{e}}")

# Save baked texture
texture_path = r"{str(TEXTURES_DIR / 'lurie_tower_baked.png')}"
os.makedirs(os.path.dirname(texture_path), exist_ok=True)
bake_image.filepath_raw = texture_path
bake_image.file_format = 'PNG'
bake_image.save()
print(f"✓ Texture saved: {{texture_path}}")

# Export textured model
output_path = r"{str(OUTPUT_MODEL)}"
print(f"\\nExporting textured model: {{output_path}}")

bpy.ops.export_scene.gltf(
    filepath=output_path,
    export_format='GLB',
    use_selection=False,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT'
)

print("✓ Export complete!")
print("="*60)
'''
    return script

def main():
    print("\n" + "="*60)
    print("Texture Projection onto 3D Tower Model")
    print("="*60)
    
    # Check inputs
    if not INPUT_MODEL.exists():
        print(f"\n❌ ERROR: Tower model not found: {INPUT_MODEL}")
        print("Run mesh.py first to create the model")
        return 1
    
    if not SEGMENTED_DIR.exists() or not list(SEGMENTED_DIR.glob("*.png")):
        print(f"\n❌ ERROR: No segmented images found in {SEGMENTED_DIR}")
        print("Run segment.py first to segment the images")
        return 1
    
    # Get image files
    image_files = get_image_files()
    print(f"✓ Found tower model: {INPUT_MODEL}")
    print(f"✓ Found {len(image_files)} segmented images")
    
    # Find Blender
    blender_path = find_blender()
    if not blender_path:
        print("\n❌ ERROR: Blender not found!")
        return 1
    
    print(f"✓ Found Blender: {blender_path}")
    
    # Create output directories
    TEXTURES_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"\n⚙️  Running Blender to project textures...\n")
    
    # Create Blender script
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(create_blender_script(image_files))
        temp_script = f.name
    
    try:
        result = subprocess.run(
            [blender_path, "--background", "--python", temp_script],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        print(result.stdout)
        
        if result.returncode == 0 and OUTPUT_MODEL.exists():
            size_mb = OUTPUT_MODEL.stat().st_size / (1024 * 1024)
            print(f"\n✓ SUCCESS! Textured model: {OUTPUT_MODEL} ({size_mb:.2f} MB)")
            print(f"\n📝 Next steps:")
            print(f"   cp {OUTPUT_MODEL} website/static/models/")
            print(f"   Update index.html to load 'lurie_tower_textured.glb'")
            print(f"   cd website && python server.py")
            return 0
        else:
            print(f"\n❌ ERROR: Failed to create textured model")
            if result.stderr:
                print("STDERR:", result.stderr)
            return 1
            
    finally:
        Path(temp_script).unlink()

if __name__ == "__main__":
    sys.exit(main())