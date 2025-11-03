import typer
import json
from pathlib import Path
from rich.console import Console
import ifcopenshell
import ifcopenshell.api
from datetime import datetime
import uuid as uuid_module

console = Console()

def create_ifc_project():
    """Creates a new IFC file with basic project structure."""
    ifc = ifcopenshell.file(schema="IFC4")
    
    # Create project hierarchy
    project = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcProject", name="DWG2IFC Project")
    
    # Create units (metric)
    ifcopenshell.api.run("unit.assign_unit", ifc, length={"is_metric": True, "raw": "METERS"})
    
    # Create site
    site = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcSite", name="Default Site")
    ifcopenshell.api.run("aggregate.assign_object", ifc, product=site, relating_object=project)
    
    # Create building
    building = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcBuilding", name="Building")
    ifcopenshell.api.run("aggregate.assign_object", ifc, product=building, relating_object=site)
    
    # Create storey
    storey = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcBuildingStorey", name="Ground Floor")
    ifcopenshell.api.run("aggregate.assign_object", ifc, product=storey, relating_object=building)
    
    return ifc, storey

def create_beam(ifc, storey, member):
    """Creates an IFC beam from a member."""
    # Extract geometry
    geom = member.get('geometry', {})
    if geom.get('type') != 'LINE':
        return None
    
    start = geom['start']
    end = geom['end']
    
    # Create beam
    beam = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcBeam", name=f"Beam-{member.get('id', 'unknown')[:8]}")
    ifcopenshell.api.run("spatial.assign_container", ifc, product=beam, relating_structure=storey)
    
    # Create simple extrusion geometry (simplified)
    # In a real implementation, you would create proper swept solid geometry
    try:
        # Create a simple axis representation
        point1 = ifc.createIfcCartesianPoint((start[0]/1000, start[1]/1000, start[2]/1000 if len(start) > 2 else 0.0))
        point2 = ifc.createIfcCartesianPoint((end[0]/1000, end[1]/1000, end[2]/1000 if len(end) > 2 else 0.0))
        polyline = ifc.createIfcPolyline([point1, point2])
        
        # Create shape representation
        axis_representation = ifc.createIfcShapeRepresentation(
            ContextOfItems=ifc.by_type("IfcGeometricRepresentationContext")[0],
            RepresentationIdentifier="Axis",
            RepresentationType="Curve2D",
            Items=[polyline]
        )
        
        product_shape = ifc.createIfcProductDefinitionShape(Representations=[axis_representation])
        beam.Representation = product_shape
    except Exception as e:
        console.print(f"[yellow]Could not create geometry for beam: {e}[/yellow]")
    
    return beam

def create_column(ifc, storey, member):
    """Creates an IFC column from a member."""
    geom = member.get('geometry', {})
    if geom.get('type') != 'LINE':
        return None
    
    start = geom['start']
    
    # Create column
    column = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcColumn", name=f"Column-{member.get('id', 'unknown')[:8]}")
    ifcopenshell.api.run("spatial.assign_container", ifc, product=column, relating_structure=storey)
    
    # Set placement at start point
    try:
        point = ifc.createIfcCartesianPoint((start[0]/1000, start[1]/1000, start[2]/1000 if len(start) > 2 else 0.0))
        axis = ifc.createIfcDirection((0.0, 0.0, 1.0))
        ref_direction = ifc.createIfcDirection((1.0, 0.0, 0.0))
        placement = ifc.createIfcAxis2Placement3D(point, axis, ref_direction)
        local_placement = ifc.createIfcLocalPlacement(RelativePlacement=placement)
        column.ObjectPlacement = local_placement
    except Exception as e:
        console.print(f"[yellow]Could not set placement for column: {e}[/yellow]")
    
    return column

def create_slab(ifc, storey, member):
    """Creates an IFC slab from a member."""
    # Create slab
    slab = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcSlab", name=f"Slab-{member.get('id', 'unknown')[:8]}")
    ifcopenshell.api.run("spatial.assign_container", ifc, product=slab, relating_structure=storey)
    
    return slab

def main(input_file: str = typer.Argument("./data/out/canonical.json", help="Input canonical JSON file"),
         output_file: str = typer.Argument("./data/out/model.ifc", help="Output IFC file path")):
    """
    Generates an IFC file from the canonical model.
    """
    console.print(f"Generating IFC from {input_file}...")
    
    # Load canonical model
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        console.print(f"[red]Error: Input file not found at {input_file}[/red]")
        raise typer.Exit(1)
    except json.JSONDecodeError:
        console.print(f"[red]Error decoding JSON from {input_file}[/red]")
        raise typer.Exit(1)
    
    # Create IFC file
    ifc, storey = create_ifc_project()
    
    members = data.get('members', [])
    console.print(f"Processing {len(members)} members...")
    
    created_count = {"beam": 0, "column": 0, "slab": 0, "other": 0}
    
    for member in members:
        member_type = member.get('type', 'unknown')
        
        if member_type == 'beam':
            if create_beam(ifc, storey, member):
                created_count['beam'] += 1
        elif member_type == 'column':
            if create_column(ifc, storey, member):
                created_count['column'] += 1
        elif member_type == 'slab':
            if create_slab(ifc, storey, member):
                created_count['slab'] += 1
        else:
            created_count['other'] += 1
    
    # Write IFC file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    ifc.write(str(output_path))
    
    console.print(f"[green]IFC file created: {output_file}[/green]")
    console.print(f"\n[cyan]Elements created:[/cyan]")
    for elem_type, count in created_count.items():
        if count > 0:
            console.print(f"  {elem_type}: {count}")

if __name__ == "__main__":
    typer.run(main)
