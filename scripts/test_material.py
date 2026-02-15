"""
Test script - apply simple red color to verify materials work
"""
import subprocess
import sys
from pathlib import Path
import tempfile

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
MODELS_DIR = PROJECT_ROOT / "data" / "models"
INPUT_MODEL = MODELS_DIR / "lurie_tower.glb"
OUTPUT_MODEL = MODELS_DIR / "lurie_tower_red_test.glb"

BLENDER_PATH = "/Applications/Blender.app/Contents/MacOS/Blender"

script = f'''
import bpy

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

bpy.ops.import_scene.gltf(filepath=r"{str(INPUT_MODEL)}")

tower = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH'][0]

if not tower.data.materials:
    mat = bpy.data.materials.new(name="RedMaterial")
    tower.data.materials.append(mat)
else:
    mat = tower.data.materials[0]

mat.use_nodes = True
nodes = mat.node_tree.nodes
nodes.clear()

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
output = nodes.new(type='ShaderNodeOutputMaterial')

bsdf.inputs['Base Color'].default_value = (1.0, 0.0, 0.0, 1.0)  # Pure red
bsdf.inputs['Emission Color'].default_value = (1.0, 0.0, 0.0, 1.0)
bsdf.inputs['Emission Strength'].default_value = 0.5

mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

bpy.ops.export_scene.gltf(
    filepath=r"{str(OUTPUT_MODEL)}",
    export_format='GLB'
)

print("EXPORTED RED TEST MODEL")
'''

with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
    f.write(script)
    temp_script = f.name

result = subprocess.run(
    [BLENDER_PATH, "--background", "--python", temp_script],
    capture_output=True,
    text=True
)

print(result.stdout)
Path(temp_script).unlink()

if OUTPUT_MODEL.exists():
    print(f"✓ Test model created: {OUTPUT_MODEL}")
    print("\nCopy and test:")
    print(f"  cp {OUTPUT_MODEL} website/static/models/")
    print(f"  Update index.html to: '/static/models/lurie_tower_red_test.glb'")