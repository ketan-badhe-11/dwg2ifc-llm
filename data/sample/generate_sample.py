"""
Generate a simple sample DXF file for testing the pipeline.
This creates a minimal structural plan with a few beams and columns.
"""

import ezdxf
from pathlib import Path

def create_sample_dxf(output_path: str):
    """Creates a simple structural plan DXF file."""
    
    # Create a new DXF document
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    
    # Create layers
    doc.layers.add(name='GRID', color=8)
    doc.layers.add(name='COLUMNS', color=1)
    doc.layers.add(name='BEAMS', color=3)
    doc.layers.add(name='SLABS', color=6)
    
    # Add grid lines (6m x 6m grid, 3x3)
    for i in range(4):
        # Horizontal grid lines
        msp.add_line((0, i * 6000), (18000, i * 6000), dxfattribs={'layer': 'GRID'})
        # Vertical grid lines
        msp.add_line((i * 6000, 0), (i * 6000, 18000), dxfattribs={'layer': 'GRID'})
    
    # Add grid labels
    grid_labels = ['A', 'B', 'C', 'D']
    for i, label in enumerate(grid_labels):
        # Horizontal labels
        msp.add_text(label, dxfattribs={'layer': 'GRID', 'height': 300}).set_placement((i * 6000, -1000))
        # Vertical labels (numbers)
        msp.add_text(str(i+1), dxfattribs={'layer': 'GRID', 'height': 300}).set_placement((-1000, i * 6000))
    
    # Add columns at grid intersections (400mm square)
    column_size = 400
    for x in range(4):
        for y in range(4):
            cx = x * 6000
            cy = y * 6000
            # Draw column as a small square
            points = [
                (cx - column_size/2, cy - column_size/2),
                (cx + column_size/2, cy - column_size/2),
                (cx + column_size/2, cy + column_size/2),
                (cx - column_size/2, cy + column_size/2),
                (cx - column_size/2, cy - column_size/2)
            ]
            msp.add_lwpolyline(points, dxfattribs={'layer': 'COLUMNS', 'closed': True})
            
            # Add column label
            msp.add_text(
                f'C{x+1}{y+1}', 
                dxfattribs={'layer': 'COLUMNS', 'height': 200}
            ).set_placement((cx - 200, cy + 600))
    
    # Add beams between columns (represented as lines)
    # Horizontal beams
    for y in range(4):
        for x in range(3):
            start_x = x * 6000
            end_x = (x + 1) * 6000
            cy = y * 6000
            msp.add_line(
                (start_x, cy), 
                (end_x, cy), 
                dxfattribs={'layer': 'BEAMS'}
            )
    
    # Vertical beams
    for x in range(4):
        for y in range(3):
            cx = x * 6000
            start_y = y * 6000
            end_y = (y + 1) * 6000
            msp.add_line(
                (cx, start_y), 
                (cx, end_y), 
                dxfattribs={'layer': 'BEAMS'}
            )
    
    # Add a slab outline (as a closed polyline)
    slab_points = [
        (0, 0),
        (18000, 0),
        (18000, 18000),
        (0, 18000),
        (0, 0)
    ]
    msp.add_lwpolyline(slab_points, dxfattribs={'layer': 'SLABS', 'closed': True})
    
    # Add title block
    msp.add_text(
        'SAMPLE STRUCTURAL PLAN', 
        dxfattribs={'layer': 'GRID', 'height': 600}
    ).set_placement((6000, 19000))
    
    msp.add_text(
        '3x3 Grid @ 6000mm | 16 Columns | Generated for dwg2ifc-llm', 
        dxfattribs={'layer': 'GRID', 'height': 300}
    ).set_placement((3000, 18200))
    
    # Save the file
    doc.saveas(output_path)
    print(f"✅ Sample DXF created: {output_path}")
    print(f"   - Grid: 3x3 @ 6m spacing")
    print(f"   - 16 columns (400mm square)")
    print(f"   - 24 beams")
    print(f"   - 1 slab outline")

if __name__ == "__main__":
    output_dir = Path(__file__).parent
    output_file = output_dir / "sample_plan.dxf"
    create_sample_dxf(str(output_file))
