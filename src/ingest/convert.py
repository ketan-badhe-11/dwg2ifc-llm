import subprocess
import typer
from pathlib import Path
from rich.console import Console

console = Console()

app = typer.Typer()

def run_command(command: str):
    """Runs a command and returns its output."""
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {command}")
        print(f"Stderr: {e.stderr}")
        return None

@app.command()
def dwg_to_dxf(input_path: Path, output_path: Path):
    """
    Converts a DWG file to DXF using LibreDWG or ODA File Converter.
    """
    if not input_path.exists():
        print(f"Error: Input file not found at {input_path}")
        raise typer.Exit(code=1)

    # Try LibreDWG first
    libredwg_command = f"dwg2dxf {input_path} -o {output_path}"
    print("Attempting conversion with LibreDWG...")
    if run_command(libredwg_command) is not None:
        print(f"Successfully converted {input_path} to {output_path} with LibreDWG.")
        raise typer.Exit()

    # Fallback to ODA File Converter (assuming it's in the PATH)
    oda_command = f"OdaFileConverter {input_path} {output_path.parent} AcDb2018 DXF"
    print("LibreDWG failed. Attempting conversion with ODA File Converter...")
    if run_command(oda_command) is not None:
        # ODA converter might have a different output naming, so we might need to rename
        # For now, assume it creates the file at output_path
        print(f"Successfully converted {input_path} with ODA File Converter.")
        raise typer.Exit()

    print("Error: Both LibreDWG and ODA File Converter failed or are not installed.")
    print("Please ensure one of them is installed and in your system's PATH.")
    raise typer.Exit(code=1)

def main(input_file: str = typer.Argument(..., help="Input DWG/DXF file path"),
         output_file: str = typer.Argument(..., help="Output DXF file path")):
    """
    Converts a DWG file to DXF using an external converter.
    If the input is already a DXF, it will be copied.
    """
    console.print(f"Attempting to convert {input_file} to {output_file}...")
    # This is a placeholder for now.
    # In a real implementation, you would call a command-line tool like
    # the ODA File Converter or LibreDWG.
    if input_file.lower().endswith(".dwg"):
        console.print("[yellow]DWG to DXF conversion is not yet implemented.[/yellow]")
        console.print("Please provide a DXF file directly.")
        # For now, we'll just simulate a successful conversion for DXF inputs.
        raise typer.Exit(code=1)
    elif input_file.lower().endswith(".dxf"):
        try:
            with open(input_file, 'rb') as f_in, open(output_file, 'wb') as f_out:
                f_out.write(f_in.read())
            console.print(f"[green]Successfully copied DXF file to {output_file}[/green]")
        except IOError as e:
            console.print(f"[red]Error copying file: {e}[/red]")
            raise typer.Exit(code=1)
    else:
        console.print(f"[red]Unsupported file format: {input_file}[/red]")
        raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
