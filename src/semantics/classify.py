import json
from pathlib import Path
import typer
from rich.console import Console
from typing import Dict, Any, List

console = Console()

# Simple rule-based mapping from layer names to semantic types.
# This should be expanded based on common conventions.
LAYER_MAPPING = {
    "grid": "grid",
    "col": "column",
    "beam": "beam",
    "slab": "slab",
    "opening": "opening",
    "found": "foundation",
    "wall": "wall",
}

def classify_entities(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Classifies entities based on layer naming conventions.
    """
    classified_entities = []
    for entity in data.get("entities", []):
        layer = entity.get("layer", "").lower()
        entity_type = "unknown"

        for keyword, semantic_type in LAYER_MAPPING.items():
            if keyword in layer:
                entity_type = semantic_type
                break
        
        classified_entity = entity.copy()
        classified_entity["semantic_type"] = entity_type
        classified_entities.append(classified_entity)
    
    return {"classified_entities": classified_entities}

def main(input_file: str = typer.Argument(..., help="Input JSON file from extraction step"),
         output_dir: str = typer.Argument("./data/stage/", help="Output directory for classified JSON file")):
    """
    Applies semantic classification rules to extracted DXF data.
    """
    console.print(f"Classifying entities from {input_file}...")
    
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        console.print(f"[red]Error: Input file not found at {input_file}[/red]")
        raise typer.Exit(1)
    except json.JSONDecodeError:
        console.print(f"[red]Error: Could not decode JSON from {input_file}[/red]")
        raise typer.Exit(1)

    classified_data = classify_entities(data)
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    output_file = output_path / f"{Path(input_file).stem}_classified.json"
    
    with open(output_file, 'w') as f:
        json.dump(classified_data, f, indent=2)
        
    console.print(f"[green]Successfully classified entities and saved to {output_file}[/green]")

if __name__ == "__main__":
    typer.run(main)
