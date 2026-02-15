"""
Apply texture atlas to the 3D tower model
Loads the model, applies UV mapping, and exports textured GLB
"""
import subprocess
import sys
from pathlib import Path
import tempfile

# Project paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = DATA_DIR / "models"
TEXTURES_DIR = DATA_DIR / "textures"
INPUT_MODEL = MODELS_DIR / "lurie_tower.glb"
TEXTURE_FILE = TEXTURES_DIR / "tower_texture_atlas.png"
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

def create_blender_script():
    """Create Blender script to apply texture to model"""
    
    script = f'''
import bpy
import os

print("="*60)
print("Applying Texture to Tower Model")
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
    print("ERROR: No mesh found!")
    import sys
    sys.exit(1)

print(f"✓ Tower object: {{tower.name}}")
print(f"  Dimensions: {{tower.dimensions.x:.1f}}m x {{tower.dimensions.y:.1f}}m x {{tower.dimensions.z:.1f}}m")

# Select tower
bpy.context.view_layer.objects.active = tower
tower.select_set(True)

# UV unwrap with smart UV project
print("\\nUV unwrapping with smart projection...")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

bpy.ops.uv.smart_project(
    angle_limit=66.0,
    island_margin=0.02,
    area_weight=0.0,
    correct_aspect=True,
    scale_to_bounds=True
)

bpy.ops.object.mode_set(mode='OBJECT')
print("✓ UV unwrapping complete")

# Load texture
texture_path = r"{str(TEXTURE_FILE)}"
print(f"\\nLoading texture: {{texture_path}}")

if not os.path.exists(texture_path):
    print("ERROR: Texture file not found!")
    import sys
    sys.exit(1)

texture_image = bpy.data.images.load(texture_path)
print(f"✓ Texture loaded: {{texture_image.size[0]}}x{{texture_image.size[1]}}")

# PACK THE TEXTURE - THIS IS CRITICAL
print("Packing texture into blend file...")
texture_image.pack()
print(f"✓ Texture packed: {{texture_image.packed_file is not None}}")

# Create/update material
print("\\nSetting up material...")

if not tower.data.materials:
    mat = bpy.data.materials.new(name="TowerMaterial")
    tower.data.materials.append(mat)
else:
    mat = tower.data.materials[0]

# Enable nodes
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear existing nodes
nodes.clear()

# Create shader nodes
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-600, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-400, 0)

image_texture = nodes.new(type='ShaderNodeTexImage')
image_texture.image = texture_image
image_texture.interpolation = 'Linear'
image_texture.extension = 'REPEAT'
image_texture.location = (-200, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (200, 0)

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (500, 0)

# Connect nodes
links.new(tex_coord.outputs['UV'], mapping.inputs['Vector'])
links.new(mapping.outputs['Vector'], image_texture.inputs['Vector'])
links.new(image_texture.outputs['Color'], bsdf.inputs['Base Color'])
links.new(image_texture.outputs['Color'], bsdf.inputs['Emission'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

print(f"Texture node image: {{image_texture.image.name}}")
print(f"Material: {{mat.name}}")

# Set material properties
mat.blend_method = 'OPAQUE'
bsdf.inputs['Roughness'].default_value = 0.5
bsdf.inputs['Metallic'].default_value = 0.0
bsdf.inputs['Emission Strength'].default_value = 0.5

print("✓ Material setup complete")

# Export textured model with EMBEDDED textures
output_path = r"{str(OUTPUT_MODEL)}"
print(f"\\nExporting textured model with embedded texture...")

bpy.ops.export_scene.gltf(
    filepath=output_path,
    export_format='GLB',
    use_selection=False,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_colors=True,
    export_image_format='AUTO',
    export_texture_dir='',  # Empty means embed
    export_keep_originals=False
)

print("✓ Export complete!")
print("="*60)
print("✓ SUCCESS! Textured model created")
print(f"✓ Output: {{output_path}}")
print("="*60)
'''
    return script

def main():
    print("\n" + "="*60)
    print("Apply Texture Atlas to 3D Tower Model")
    print("="*60)
    
    # Check inputs
    if not INPUT_MODEL.exists():
        print(f"\n❌ ERROR: Tower model not found: {INPUT_MODEL}")
        return 1
    
    if not TEXTURE_FILE.exists():
        print(f"\n❌ ERROR: Texture atlas not found: {TEXTURE_FILE}")
        print("Run texture.py first")
        return 1
    
    print(f"✓ Found tower model: {INPUT_MODEL}")
    print(f"✓ Found texture atlas: {TEXTURE_FILE}")
    
    # Find Blender
    blender_path = find_blender()
    if not blender_path:
        print("\n❌ ERROR: Blender not found!")
        return 1
    
    print(f"✓ Found Blender: {blender_path}")
    
    print(f"\n⚙️  Running Blender to apply texture...\n")
    
    # Create Blender script
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(create_blender_script())
        temp_script = f.name
    
    try:
        result = subprocess.run(
            [blender_path, "--background", "--python", temp_script],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        print(result.stdout)
        
        if result.returncode == 0 and OUTPUT_MODEL.exists():
            size_mb = OUTPUT_MODEL.stat().st_size / (1024 * 1024)
            print(f"\n✓ SUCCESS! Textured model: {OUTPUT_MODEL} ({size_mb:.2f} MB)")
            
            if size_mb < 1.0:
                print(f"\n⚠️  WARNING: File size is very small ({size_mb:.2f} MB)")
                print("   Texture may not be embedded properly")
            else:
                print(f"   ✓ File size looks good - texture is embedded!")
            
            print(f"\n📝 Final steps:")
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