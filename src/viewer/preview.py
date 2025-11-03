import typer
from pathlib import Path
from rich.console import Console
import subprocess
import sys
import platform

console = Console()

def open_with_blenderbim(ifc_file: str):
    """Attempts to open the IFC file with BlenderBIM."""
    console.print("[cyan]Opening with BlenderBIM...[/cyan]")
    console.print("\n[yellow]Note: This requires Blender with the BlenderBIM add-on installed.[/yellow]")
    console.print("Download from: https://blenderbim.org/\n")
    
    # Try to find Blender
    blender_paths = []
    
    if platform.system() == "Windows":
        blender_paths = [
            r"C:\Program Files\Blender Foundation\Blender\blender.exe",
            r"C:\Program Files\Blender Foundation\Blender 3.6\blender.exe",
            r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
        ]
    elif platform.system() == "Darwin":  # macOS
        blender_paths = [
            "/Applications/Blender.app/Contents/MacOS/Blender",
        ]
    else:  # Linux
        blender_paths = [
            "/usr/bin/blender",
            "/usr/local/bin/blender",
        ]
    
    for blender_path in blender_paths:
        if Path(blender_path).exists():
            try:
                subprocess.Popen([blender_path, ifc_file])
                console.print(f"[green]Opened {ifc_file} with Blender[/green]")
                return True
            except Exception as e:
                console.print(f"[red]Error launching Blender: {e}[/red]")
                return False
    
    console.print("[yellow]Blender not found in standard locations.[/yellow]")
    console.print(f"[cyan]Please manually open the file: {ifc_file}[/cyan]")
    return False

def export_to_gltf(ifc_file: str, output_file: str):
    """Exports IFC to glTF for web viewing (requires IfcConvert)."""
    console.print(f"Exporting {ifc_file} to glTF...")
    
    # IfcConvert is part of IfcOpenShell
    try:
        result = subprocess.run(
            ["IfcConvert", ifc_file, output_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            console.print(f"[green]Exported to {output_file}[/green]")
            return True
        else:
            console.print(f"[red]IfcConvert failed: {result.stderr}[/red]")
            return False
            
    except FileNotFoundError:
        console.print("[yellow]IfcConvert not found. Install IfcOpenShell command-line tools.[/yellow]")
        return False
    except Exception as e:
        console.print(f"[red]Error exporting to glTF: {e}[/red]")
        return False

def main(file: str = typer.Option("./data/out/model.ifc", "--file", help="IFC file to preview"),
         export_gltf: bool = typer.Option(False, help="Export to glTF format"),
         gltf_output: str = typer.Option("./data/out/model.gltf", help="glTF output path")):
    """
    Opens an IFC file for preview or exports to glTF.
    """
    ifc_path = Path(file)
    
    if not ifc_path.exists():
        console.print(f"[red]Error: IFC file not found at {file}[/red]")
        console.print("\n[cyan]To generate an IFC file, run:[/cyan]")
        console.print("  python -m src.ifc.make_ifc")
        raise typer.Exit(1)
    
    console.print(f"[cyan]IFC file: {file}[/cyan]")
    
    if export_gltf:
        export_to_gltf(file, gltf_output)
    else:
        open_with_blenderbim(file)
    
    console.print("\n[cyan]Alternative viewers:[/cyan]")
    console.print("  - BlenderBIM: https://blenderbim.org/")
    console.print("  - FreeCAD: https://www.freecad.org/")
    console.print("  - BIM Vision (Windows): https://bimvision.eu/")
    console.print("  - Online: https://ifcviewer.com/")

if __name__ == "__main__":
    typer.run(main)
