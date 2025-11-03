import psycopg2
from psycopg2.extras import Json
import json
from pathlib import Path
import typer
from sqlalchemy import create_engine, text
from .schema import CanonicalModel

app = typer.Typer()

DB_URL = "postgresql://user:password@localhost:5432/dwg2ifc"

def create_tables(engine):
    """Creates the necessary tables in the database."""
    with engine.connect() as connection:
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS projects (
                id UUID PRIMARY KEY,
                name VARCHAR(255),
                units VARCHAR(10)
            );
        """))
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS members (
                id UUID PRIMARY KEY,
                project_id UUID REFERENCES projects(id),
                type VARCHAR(50),
                geometry GEOMETRY,
                length FLOAT,
                centroid GEOMETRY,
                orientation FLOAT,
                source_ref VARCHAR(255)
            );
        """))
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS clashes (
                id UUID PRIMARY KEY,
                project_id UUID REFERENCES projects(id),
                member1_id UUID REFERENCES members(id),
                member2_id UUID REFERENCES members(id),
                details TEXT
            );
        """))
        # Create spatial indexes
        connection.execute(text("CREATE INDEX IF NOT EXISTS members_geom_idx ON members USING GIST (geometry);"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS members_centroid_idx ON members USING GIST (centroid);"))
        connection.commit()

def wkt_from_geojson(geom: dict):
    """Converts GeoJSON-like geometry to WKT."""
    if not geom:
        return None
    
    geom_type = geom['type'].upper()
    coords = geom['coordinates']

    if geom_type == 'LINESTRING':
        return f"LINESTRING({', '.join(f'{p[0]} {p[1]}' for p in coords)})"
    elif geom_type == 'POLYGON':
        return f"POLYGON(({', '.join(f'{p[0]} {p[1]}' for p in coords[0])}))"
    elif geom_type in ['POINT', 'CIRCLE']:
        center = geom.get('center', coords)
        return f"POINT({center[0]} {center[1]})"
    return None

@app.command()
def load_db(
    input_path: Path = typer.Option(..., "--in", help="Input canonical JSON file.")
):
    """
    Loads the canonical model data into the PostGIS database.
    """
    if not input_path.exists():
        print(f"Error: Input file not found at {input_path}")
        raise typer.Exit(code=1)

    try:
        engine = create_engine(DB_URL)
        create_tables(engine)

        with open(input_path, 'r') as f:
            model = CanonicalModel.model_validate_json(f.read())

        with engine.connect() as connection:
            # Insert project
            connection.execute(
                text("INSERT INTO projects (id, name, units) VALUES (:id, :name, :units) ON CONFLICT (id) DO NOTHING;"),
                [model.project.model_dump()]
            )

            # Insert members
            for member in model.members:
                geom_wkt = wkt_from_geojson(member.geometry)
                centroid_wkt = wkt_from_geojson({"type": "Point", "coordinates": member.centroid}) if member.centroid else None
                
                connection.execute(
                    text("""
                        INSERT INTO members (id, project_id, type, geometry, length, centroid, orientation, source_ref)
                        VALUES (:id, :project_id, :type, ST_GeomFromText(:geometry), :length, ST_GeomFromText(:centroid), :orientation, :source_ref)
                        ON CONFLICT (id) DO NOTHING;
                    """),
                    {
                        "id": member.id,
                        "project_id": model.project.id,
                        "type": member.type,
                        "geometry": geom_wkt,
                        "length": member.length,
                        "centroid": centroid_wkt,
                        "orientation": member.orientation,
                        "source_ref": member.source_ref
                    }
                )
            connection.commit()

        print(f"Successfully loaded data for project {model.project.name} into the database.")

    except Exception as e:
        print(f"An error occurred during database loading: {e}")
        raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
