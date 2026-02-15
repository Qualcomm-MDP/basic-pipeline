"""
Create Lurie Tower mesh directly from OSM coordinates
Blender Python API
"""
import subprocess
import sys
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

# Project paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = DATA_DIR / "models"
OSM_FILE = DATA_DIR / "lurie_tower.osm"
OUTPUT_FILE = MODELS_DIR / "lurie_tower.glb"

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

def parse_osm_file():
    """Extract building footprint and height from OSM XML"""
    tree = ET.parse(OSM_FILE)
    root = tree.getroot()
    
    # Get nodes (coordinates)
    nodes = {}
    for node in root.findall('node'):
        node_id = node.get('id')
        lat = float(node.get('lat'))
        lon = float(node.get('lon'))
        nodes[node_id] = (lat, lon)
    
    # Get way (building outline and tags)
    way = root.find('way')
    building_name = None
    height = None
    
    for tag in way.findall('tag'):
        if tag.get('k') == 'name':
            building_name = tag.get('v')
        elif tag.get('k') == 'height':
            height = float(tag.get('v'))
    
    # Get node references (building footprint)
    footprint = []
    for nd in way.findall('nd'):
        node_id = nd.get('ref')
        if node_id in nodes:
            footprint.append(nodes[node_id])
    
    return {
        'name': building_name,
        'height': height,
        'footprint': footprint
    }

def create_blender_script(building_data):
    """Create Blender script to build the tower geometry"""
    
    # Convert lat/lon to local XY coordinates (simple mercator-like projection)
    footprint = building_data['footprint']
    
    # Calculate center for origin
    center_lat = sum(p[0] for p in footprint) / len(footprint)
    center_lon = sum(p[1] for p in footprint) / len(footprint)
    
    # Convert to meters (approximate)
    # 1 degree latitude ≈ 111km, 1 degree longitude varies by latitude
    lat_scale = 111000  # meters per degree
    lon_scale = 111000 * 0.75  # approximate for Michigan latitude (~42°)
    
    # Convert footprint to local XY coordinates in meters
    local_coords = []
    for lat, lon in footprint:
        x = (lon - center_lon) * lon_scale
        y = (lat - center_lat) * lat_scale
        local_coords.append((x, y))
    
    height = building_data['height']
    name = building_data['name']
    
    script = f'''
import bpy
import bmesh

print("="*60)
print("Creating Lurie Tower Geometry")
print("="*60)

# Clear default scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Building data
name = "{name}"
height = {height}
footprint_2d = {local_coords}

print(f"Building: {{name}}")
print(f"Height: {{height}}m")
print(f"Footprint: {{len(footprint_2d)}} vertices")

# Create mesh
mesh = bpy.data.meshes.new(name)
obj = bpy.data.objects.new(name, mesh)
bpy.context.collection.objects.link(obj)

# Create the geometry using bmesh
bm = bmesh.new()

# Create base vertices at ground level (Z=0)
base_verts = []
for x, y in footprint_2d:
    v = bm.verts.new((x, y, 0))
    base_verts.append(v)

# Create top vertices at height
top_verts = []
for x, y in footprint_2d:
    v = bm.verts.new((x, y, height))
    top_verts.append(v)

# Create bottom face
bm.faces.new(base_verts)

# Create top face  
bm.faces.new(reversed(top_verts))

# Create side faces
for i in range(len(base_verts) - 1):
    v1 = base_verts[i]
    v2 = base_verts[i + 1]
    v3 = top_verts[i + 1]
    v4 = top_verts[i]
    bm.faces.new([v1, v2, v3, v4])

# Update mesh
bm.to_mesh(mesh)
bm.free()

# Recalculate normals
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# Add material
mat = bpy.data.materials.new(name="TowerMaterial")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.7, 0.7, 0.7, 1.0)
obj.data.materials.append(mat)

print("✓ Geometry created successfully!")
print(f"  Dimensions: {{obj.dimensions.x:.1f}}m x {{obj.dimensions.y:.1f}}m x {{obj.dimensions.z:.1f}}m")

# Export as GLB
output_path = r"{str(OUTPUT_FILE)}"
print(f"\\nExporting to: {{output_path}}")

bpy.ops.export_scene.gltf(
    filepath=output_path,
    export_format='GLB',
    use_selection=False,
    export_texcoords=True,
    export_normals=True
)

print("✓ Successfully exported GLB!")
'''
    return script

def main():
    print("\n" + "="*60)
    print("Lurie Tower Direct Geometry Creation")
    print("="*60)
    
    if not OSM_FILE.exists():
        print(f"\n ERROR: OSM file not found: {OSM_FILE}")
        return 1
    
    print(f"✓ Found OSM file: {OSM_FILE}")
    
    # Parse OSM data
    print("📖 Parsing OSM XML...")
    building_data = parse_osm_file()
    print(f"✓ Building: {building_data['name']}")
    print(f"✓ Height: {building_data['height']}m")
    print(f"✓ Footprint: {len(building_data['footprint'])} vertices")
    
    # Find Blender
    blender_path = find_blender()
    if not blender_path:
        print("\n ERROR: Blender not found!")
        return 1
    
    print(f"✓ Found Blender: {blender_path}")
    
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"\n Creating tower geometry in Blender...\n")
    
    # Create Blender script
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(create_blender_script(building_data))
        temp_script = f.name
    
    try:
        result = subprocess.run(
            [blender_path, "--background", "--python", temp_script],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        print(result.stdout)
        
        if result.returncode == 0 and OUTPUT_FILE.exists():
            size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
            print(f"\n✓ SUCCESS! GLB file: {OUTPUT_FILE} ({size_mb:.2f} MB)")
            print(f"\n Next steps:")
            print(f"   cp {OUTPUT_FILE} website/static/models/")
            print(f"   cd website && python server.py")
            return 0
        else:
            print(f"\n ERROR: Failed to create GLB")
            if result.stderr:
                print("STDERR:", result.stderr)
            return 1
            
    finally:
        Path(temp_script).unlink()

if __name__ == "__main__":
    sys.exit(main())