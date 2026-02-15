"""
Create a simple placeholder GLB for testing the viewer
"""
import numpy as np
from pathlib import Path
import sys

# Try to import trimesh, install if needed
try:
    import trimesh
except ImportError:
    print("Installing trimesh...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "trimesh"])
    import trimesh

sys.path.append(str(Path(__file__).parent.parent))
from config import *

def create_placeholder_model():
    """Create a simple tower-like structure as placeholder"""
    print("Creating placeholder model...")
    
    # Create a simple tower (stack of boxes)
    meshes = []
    
    # Base
    base = trimesh.creation.box(extents=[20, 5, 20])
    base.apply_translation([0, 2.5, 0])
    base.visual.vertex_colors = [100, 100, 100, 255]
    meshes.append(base)
    
    # Middle section
    middle = trimesh.creation.box(extents=[15, 30, 15])
    middle.apply_translation([0, 20, 0])
    middle.visual.vertex_colors = [150, 120, 100, 255]
    meshes.append(middle)
    
    # Top section
    top = trimesh.creation.box(extents=[12, 15, 12])
    top.apply_translation([0, 42.5, 0])
    top.visual.vertex_colors = [120, 100, 80, 255]
    meshes.append(top)
    
    # Roof (pyramid)
    roof = trimesh.creation.cone(radius=8, height=10, sections=4)
    roof.apply_translation([0, 55, 0])
    roof.visual.vertex_colors = [80, 60, 60, 255]
    meshes.append(roof)
    
    # Combine all meshes
    combined = trimesh.util.concatenate(meshes)
    
    # Save as GLB
    output_path = WEBSITE_DIR / "static" / "models" / "clock_tower.glb"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    combined.export(output_path)
    print(f"✅ Placeholder model saved to: {output_path}")
    print(f"   Vertices: {len(combined.vertices)}")
    print(f"   Faces: {len(combined.faces)}")

if __name__ == "__main__":
    WEBSITE_DIR = Path(__file__).parent.parent / "website"
    create_placeholder_model()