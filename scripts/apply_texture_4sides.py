"""
Apply 4-sided texture to tower in Blender with proper UV unwrapping
"""
import subprocess
import sys
from pathlib import Path
import tempfile

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
MODELS_DIR = PROJECT_ROOT / "data" / "models"
TEXTURES_DIR = PROJECT_ROOT / "data" / "textures"
INPUT_MODEL = MODELS_DIR / "lurie_tower.glb"
TEXTURE_FILE = TEXTURES_DIR / "tower_texture_4sides.png"
OUTPUT_MODEL = MODELS_DIR / "lurie_tower_textured_4sides.glb"

BLENDER_PATH = "/Applications/Blender.app/Contents/MacOS/Blender"

def create_blender_script():
    script = f'''
import bpy
import bmesh

print("="*60)
print("Applying 4-Sided Texture with Proper UV Unwrapping")
print("="*60)

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import model
print(f"Loading model...")
bpy.ops.import_scene.gltf(filepath=r"{str(INPUT_MODEL)}")

# Get tower object
tower = None
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        tower = obj
        break

if tower is None:
    print("ERROR: No mesh found!")
    import sys
    sys.exit(1)

print(f"✓ Tower: {{tower.name}}")
print(f"  Dimensions: {{tower.dimensions.x:.1f}}m x {{tower.dimensions.y:.1f}}m x {{tower.dimensions.z:.1f}}m")

bpy.context.view_layer.objects.active = tower
tower.select_set(True)

# UV unwrap with Smart UV Project 
print("\\nUV unwrapping with Smart UV Project...")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

bpy.ops.uv.smart_project(
    angle_limit=66.0,
    island_margin=0.05,
    area_weight=1.0,
    correct_aspect=True,
    scale_to_bounds=False
)

bpy.ops.object.mode_set(mode='OBJECT')
print("✓ UV unwrapping complete")

# Load and pack texture
print(f"\\nLoading texture...")
texture_image = bpy.data.images.load(r"{str(TEXTURE_FILE)}")
texture_image.pack()
print(f"✓ Texture loaded and packed: {{texture_image.size[0]}}x{{texture_image.size[1]}}")
print(f"✓ Texture is packed: {{texture_image.packed_file is not None}}")

# Create material with texture
print("\\nSetting up material...")

if not tower.data.materials:
    mat = bpy.data.materials.new(name="TowerMaterial")
    tower.data.materials.append(mat)
else:
    mat = tower.data.materials[0]

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Create shader nodes
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-400, 0)

image_texture = nodes.new(type='ShaderNodeTexImage')
image_texture.image = texture_image
image_texture.interpolation = 'Linear'
image_texture.location = (-200, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (0, 0)
bsdf.inputs['Roughness'].default_value = 0.6
bsdf.inputs['Metallic'].default_value = 0.0

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (300, 0)

# Connect nodes
links.new(tex_coord.outputs['UV'], image_texture.inputs['Vector'])
links.new(image_texture.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

mat.blend_method = 'OPAQUE'

print(f"✓ Material: {{mat.name}}")
print(f"✓ Texture node connected")

# Export with embedded texture
print(f"\\nExporting to GLB...")
bpy.ops.export_scene.gltf(
    filepath=r"{str(OUTPUT_MODEL)}",
    export_format='GLB',
    use_selection=False,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_colors=True,
    export_image_format='AUTO'
)

print("="*60)
print("✓ SUCCESS! Textured model exported")
print("="*60)
'''
    return script

def main():
    print("\n" + "="*60)
    print("Apply 4-Sided Texture in Blender")
    print("="*60)
    
    if not INPUT_MODEL.exists():
        print(f"\n Model not found: {INPUT_MODEL}")
        return 1
    
    if not TEXTURE_FILE.exists():
        print(f"\n Texture not found: {TEXTURE_FILE}")
        print("Run: python scripts/texture.py")
        return 1
    
    if not Path(BLENDER_PATH).exists():
        print(f"\n Blender not found: {BLENDER_PATH}")
        return 1
    
    print(f"✓ Model: {INPUT_MODEL}")
    print(f"✓ Texture: {TEXTURE_FILE}")
    print(f"✓ Blender: {BLENDER_PATH}")
    print(f"\n⚙️  Running Blender to apply texture...\n")
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(create_blender_script())
        temp_script = f.name
    
    try:
        result = subprocess.run(
            [BLENDER_PATH, "--background", "--python", temp_script],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        print(result.stdout)
        
        if result.returncode != 0:
            print("\n Blender script failed")
            if result.stderr:
                print("STDERR:", result.stderr)
            return 1
        
        if OUTPUT_MODEL.exists():
            size_mb = OUTPUT_MODEL.stat().st_size / (1024 * 1024)
            print(f"\n✓ Textured model created: {OUTPUT_MODEL}")
            print(f"✓ File size: {size_mb:.2f} MB")
            
            if size_mb < 1.0:
                print(f"\n  WARNING: File is very small - texture may not be embedded")
            
            print(f"\nNext steps:")
            print(f"   cp {OUTPUT_MODEL} website/static/models/")
            print(f"   Update index.html to load 'lurie_tower_textured_4sides.glb'")
            print(f"   Refresh browser")
            return 0
        else:
            print("\n Output file not created")
            return 1
            
    finally:
        Path(temp_script).unlink()

if __name__ == "__main__":
    sys.exit(main())