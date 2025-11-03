import typer
import json
import psycopg2
from pathlib import Path
from rich.console import Console
from shapely.geometry import shape, LineString, Point, Polygon
from shapely import ops
from rtree import index
from .schema import CanonicalModel, Member
from typing import List, Dict, Any
import uuid

console = Console()

def member_to_shapely(member: Member):
    """Converts a member's geometry to a Shapely object."""
    geom = member.geometry
    
    if geom.get('type') == 'LINE':
        return LineString([geom['start'][:2], geom['end'][:2]])
    elif geom.get('type') == 'CIRCLE':
        center = geom['center'][:2]
        radius = geom['radius']
        # Approximate circle as a point for simplicity
        # In a real implementation, you'd create a polygon approximation
        return Point(center).buffer(radius)
    elif geom.get('type') == 'LWPOLYLINE':
        points = [(p[0], p[1]) for p in geom['points']]
        if geom.get('closed'):
            return Polygon(points)
        else:
            return LineString(points)
    
    # Default: return a point if we have a centroid
    if member.attributes.centroid:
        return Point(member.attributes.centroid[:2])
    
    return None

def detect_clashes_rtree(model: CanonicalModel) -> List[Dict[str, Any]]:
    """Detects spatial clashes using R-tree spatial indexing."""
    clashes = []
    
    # Build R-tree index
    idx = index.Index()
    member_geoms = {}
    
    console.print("Building spatial index...")
    for i, member in enumerate(model.members):
        geom = member_to_shapely(member)
        if geom and geom.is_valid:
            member_geoms[member.id] = geom
            idx.insert(i, geom.bounds, obj=member.id)
    
    console.print(f"Checking {len(member_geoms)} members for clashes...")
    
    # Check for intersections
    checked_pairs = set()
    for i, member_a in enumerate(model.members):
        if member_a.id not in member_geoms:
            continue
        
        geom_a = member_geoms[member_a.id]
        
        # Query R-tree for nearby members
        for j in idx.intersection(geom_a.bounds, objects=True):
            member_b_id = j.object
            
            # Skip self-intersection and already checked pairs
            if member_a.id == member_b_id:
                continue
            
            pair = tuple(sorted([member_a.id, member_b_id]))
            if pair in checked_pairs:
                continue
            checked_pairs.add(pair)
            
            # Check actual intersection
            geom_b = member_geoms[member_b_id]
            if geom_a.intersects(geom_b):
                intersection = geom_a.intersection(geom_b)
                
                # Find member_b object
                member_b = next((m for m in model.members if m.id == member_b_id), None)
                
                if member_b:
                    clashes.append({
                        "id": str(uuid.uuid4()),
                        "member_a_id": member_a.id,
                        "member_a_type": member_a.type,
                        "member_b_id": member_b.id,
                        "member_b_type": member_b.type,
                        "intersection_type": intersection.geom_type,
                        "intersection_area": intersection.area if hasattr(intersection, 'area') else 0,
                        "intersection_length": intersection.length if hasattr(intersection, 'length') else 0
                    })
    
    return clashes

def save_clashes_to_db(clashes: List[Dict[str, Any]], db_conn_str: str):
    """Saves detected clashes to the database."""
    try:
        conn = psycopg2.connect(db_conn_str)
        with conn.cursor() as cur:
            for clash in clashes:
                cur.execute(
                    """
                    INSERT INTO clashes (id, member_a_id, member_b_id, clash_geom)
                    VALUES (%s, %s, %s, NULL)
                    ON CONFLICT DO NOTHING
                    """,
                    (clash['id'], clash['member_a_id'], clash['member_b_id'])
                )
        conn.commit()
        conn.close()
        console.print(f"[green]Saved {len(clashes)} clashes to database.[/green]")
    except Exception as e:
        console.print(f"[yellow]Could not save to database: {e}[/yellow]")

def main(input_file: str = typer.Argument("./data/out/canonical.json", help="Input canonical JSON file"),
         output_dir: str = typer.Argument("./data/out/", help="Output directory for clash report"),
         db_conn_str: str = typer.Option("", help="Database connection string (optional)"),
         save_to_db: bool = typer.Option(False, help="Save clashes to database")):
    """
    Detects spatial clashes between members using Shapely and R-tree.
    """
    console.print(f"Detecting clashes in {input_file}...")
    
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
            model = CanonicalModel.model_validate(data)
    except FileNotFoundError:
        console.print(f"[red]Error: Input file not found at {input_file}[/red]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error validating canonical model: {e}[/red]")
        raise typer.Exit(1)

    clashes = detect_clashes_rtree(model)
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    output_file = output_path / "clashes.json"
    
    report = {
        "project": model.project.name,
        "total_members": len(model.members),
        "clashes_count": len(clashes),
        "clashes": clashes
    }
    
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    if clashes:
        console.print(f"[yellow]Found {len(clashes)} clashes.[/yellow]")
    else:
        console.print("[green]No clashes detected![/green]")
    
    console.print(f"[green]Clash report saved to {output_file}[/green]")
    
    if save_to_db and db_conn_str:
        save_clashes_to_db(clashes, db_conn_str)

if __name__ == "__main__":
    typer.run(main)
