"""
Optional: Demonstrates using pythonocc-core (OpenCASCADE) to create
manufacturable B-Rep solids with features like bolt holes before
converting to IFC geometry.

This is a demonstration of advanced geometry creation. In a production
system, you would use this for components that need precise manufacturing
geometry (connection plates, custom profiles, etc.).

Requirements:
- pythonocc-core (OpenCASCADE Python bindings)

Note: pythonocc-core can be challenging to install. This is optional functionality.
"""

import typer
from rich.console import Console

console = Console()

def create_plate_with_holes(width: float, height: float, thickness: float, bolt_pattern: list):
    """
    Creates a steel plate with bolt holes using OpenCASCADE.
    
    Args:
        width: Plate width in mm
        height: Plate height in mm
        thickness: Plate thickness in mm
        bolt_pattern: List of (x, y, diameter) tuples for bolt holes
    
    Returns:
        TopoDS_Shape: The B-Rep solid
    """
    try:
        from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
        from OCC.Core.gp import gp_Pnt, gp_Ax2, gp_Dir
        from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Cut
        
        # Create base plate
        plate = BRepPrimAPI_MakeBox(width, height, thickness).Shape()
        
        # Subtract bolt holes
        for x, y, diameter in bolt_pattern:
            # Create cylinder for hole
            axis = gp_Ax2(gp_Pnt(x, y, 0), gp_Dir(0, 0, 1))
            hole = BRepPrimAPI_MakeCylinder(axis, diameter / 2, thickness).Shape()
            
            # Subtract from plate
            plate = BRepAlgoAPI_Cut(plate, hole).Shape()
        
        console.print(f"[green]Created plate {width}x{height}x{thickness}mm with {len(bolt_pattern)} holes[/green]")
        return plate
        
    except ImportError:
        console.print("[yellow]pythonocc-core not installed. This is optional functionality.[/yellow]")
        return None
    except Exception as e:
        console.print(f"[red]Error creating B-Rep geometry: {e}[/red]")
        return None

def export_to_step(shape, output_file: str):
    """Exports a B-Rep shape to STEP format."""
    try:
        from OCC.Extend.DataExchange import write_step_file
        
        write_step_file(shape, output_file)
        console.print(f"[green]Exported B-Rep to {output_file}[/green]")
        return True
    except ImportError:
        console.print("[yellow]pythonocc-core not installed.[/yellow]")
        return False
    except Exception as e:
        console.print(f"[red]Error exporting STEP file: {e}[/red]")
        return False

def main(output_file: str = typer.Argument("./data/out/connection_plate.step", help="Output STEP file")):
    """
    Demonstrates creating manufacturable B-Rep solids with OpenCASCADE.
    """
    console.print("Creating demo connection plate with bolt holes...")
    
    # Example: 300x200x10mm plate with 4 corner bolt holes
    bolt_pattern = [
        (30, 30, 20),    # x, y, diameter (mm)
        (270, 30, 20),
        (30, 170, 20),
        (270, 170, 20)
    ]
    
    shape = create_plate_with_holes(
        width=300,
        height=200,
        thickness=10,
        bolt_pattern=bolt_pattern
    )
    
    if shape:
        export_to_step(shape, output_file)
        console.print("\n[cyan]This B-Rep can be:[/cyan]")
        console.print("1. Converted to IFC using IfcOpenShell")
        console.print("2. Sent directly to CNC/manufacturing")
        console.print("3. Used for detailed FEA analysis")
    else:
        console.print("[yellow]Install pythonocc-core to use this functionality:[/yellow]")
        console.print("  conda install -c conda-forge pythonocc-core")

if __name__ == "__main__":
    typer.run(main)
