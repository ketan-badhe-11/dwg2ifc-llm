import json
from pathlib import Path
import typer
from uuid import uuid4
from shapely.geometry import LineString, Polygon, Point
from .schema import CanonicalModel, Project, Member, Node
import math
from rich.console import Console

app = typer.Typer()
console = Console()

def calculate_attributes(geometry: dict):
    """Calculates derived attributes like length and centroid."""
    length = None
    centroid = None
    orientation = None

    if geometry["type"] == "LineString":
        line = LineString(geometry["coordinates"])
        length = line.length
        centroid = list(line.centroid.coords)[0]
        # A simple orientation for lines
        p1, p2 = line.coords
        orientation = (p2[1] - p1[1]) / (p2[0] - p1[0]) if (p2[0] - p1[0]) != 0 else float('inf')
    elif geometry["type"] == "Polygon":
        poly = Polygon(geometry["coordinates"][0])
        length = poly.length # Perimeter
        centroid = list(poly.centroid.coords)[0]
    elif geometry["type"] == "Circle":
        centroid = geometry["center"]
        length = 2 * 3.14159 * geometry["radius"] # Circumference

    return length, centroid, orientation

def build_canonical_model(classified_data, project_name: str):
    """
    Converts classified entities into the canonical model format.
    """
    project = Project(name=project_name, units="mm")
    model = CanonicalModel(project=project)

    for entity in classified_data.get("classified_entities", []):
        if entity.get("semantic_type") != "unknown":
            attributes = calculate_attributes(entity)
            member = Member(
                id=uuid4(),
                type=entity["semantic_type"],
                geometry=entity, # Keep original geometry for now
                attributes=attributes,
                source_refs=[f"layer:{entity['layer']}"] # Example source ref
            )
            model.members.append(member)
            
    return model

@app.command()
def build_canonical(
    input_path: Path = typer.Option(..., "--in", help="Input classified JSON file."),
    output_dir: Path = typer.Option(..., "--out", help="Output directory for the canonical JSON."),
    project_name: str = typer.Option("default-project", help="Name of the project")
):
    """
    Converts classified semantic objects into the canonical JSON model.
    """
    console.print(f"Building canonical model from {input_path}...")
    
    if not input_path.exists():
        console.print(f"[red]Error: Input file not found at {input_path}[/red]")
        raise typer.Exit(code=1)

    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        with open(input_path, 'r') as f:
            data = json.load(f)

        canonical_model = build_canonical_model(data, project_name)
        
        output_path = output_dir / "canonical.json"
        with open(output_path, 'w') as f:
            f.write(canonical_model.model_dump_json(indent=2))
            
        console.print(f"[green]Successfully built canonical model and saved to {output_path}[/green]")

    except json.JSONDecodeError:
        console.print(f"[red]Error: Invalid JSON file at {input_path}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"An unexpected error occurred: {e}")
        raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
