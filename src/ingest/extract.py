import ezdxf
import json
from pathlib import Path
import typer
from rich.progress import track
from rich.console import Console

app = typer.Typer()
console = Console()

def get_geometry(entity):
    """Extracts geometry from a DXF entity."""
    if entity.dxftype() == 'LINE':
        return {"type": "LineString", "coordinates": [list(entity.dxf.start)[:2], list(entity.dxf.end)[:2]]}
    elif entity.dxftype() == 'LWPOLYLINE' or entity.dxftype() == 'POLYLINE':
        points = [list(p)[:2] for p in entity.get_points()]
        return {"type": "LineString" if not entity.is_closed else "Polygon", "coordinates": [points] if entity.is_closed else points}
    elif entity.dxftype() == 'CIRCLE':
        # Representing circle as a center point and radius for now
        return {"type": "Circle", "center": list(entity.dxf.center)[:2], "radius": entity.dxf.radius}
    elif entity.dxftype() == 'ARC':
        # Representing arc as center, radius, start/end angles
        return {"type": "Arc", "center": list(entity.dxf.center)[:2], "radius": entity.dxf.radius, "start_angle": entity.dxf.start_angle, "end_angle": entity.dxf.end_angle}
    return None

def get_text_info(entity):
    """Extracts text information from a DXF entity."""
    if entity.dxftype() in ['TEXT', 'MTEXT']:
        return {
            "text": entity.dxf.text if entity.dxftype() == 'TEXT' else entity.text,
            "position": list(entity.dxf.insert)[:2],
            "height": entity.dxf.height,
            "rotation": entity.dxf.rotation if hasattr(entity.dxf, 'rotation') else 0
        }
    return None

def process_entities(entities, doc):
    """Processes a list of entities, exploding blocks if necessary."""
    output_features = []
    for entity in entities:
        if entity.dxftype() == 'INSERT':
            # Explode block inserts
            try:
                for sub_entity in entity.virtual_entities():
                    feature = process_single_entity(sub_entity, doc)
                    if feature:
                        output_features.append(feature)
            except Exception as e:
                console.print(f"[yellow]Could not process block reference {entity}: {e}[/yellow]")
        else:
            feature = process_single_entity(entity, doc)
            if feature:
                output_features.append(feature)
    return output_features

def process_single_entity(entity, doc):
    """Processes a single DXF entity."""
    layer_name = entity.dxf.layer
    geometry = get_geometry(entity)
    text_info = get_text_info(entity)

    if geometry or text_info:
        feature = {
            "type": "Feature",
            "properties": {
                "layer": layer_name,
                "type": entity.dxftype(),
            },
            "geometry": geometry
        }
        if text_info:
            feature["properties"].update(text_info)
        return feature
    return None

@app.command()
def extract_dxf(
    input_path: Path = typer.Option(..., "--in", help="Input DXF file path"),
    output_dir: Path = typer.Option(..., "--out", help="Output directory for GeoJSON files")
):
    """
    Extracts entities from a DXF file and saves them as GeoJSON-like files.
    """
    if not input_path.exists():
        console.print(f"[red]Error: Input file not found at {input_path}[/red]")
        raise typer.Exit(code=1)

    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        doc = ezdxf.readfile(input_path)
        msp = doc.modelspace()
        
        features = process_entities(track(msp, description="Extracting entities..."), doc)

        output_data = {
            "type": "FeatureCollection",
            "features": features
        }

        output_path = output_dir / f"{input_path.stem}.json"
        with open(output_path, 'w') as f:
            json.dump(output_data, f, indent=2)

        console.print(f"[green]Successfully extracted {len(features)} features to {output_path}[/green]")

    except IOError:
        console.print(f"[red]Error: Could not read DXF file at {input_path}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]An unexpected error occurred: {e}[/red]")
        raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
