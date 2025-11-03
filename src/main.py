"""
Main CLI entrypoint for the DWG2IFC pipeline.

Usage:
    python -m src.main fullrun --in ./data/sample/plan.dxf --out ./data/out/
    python -m src.main ingest --in ./data/sample/plan.dxf
    python -m src.main classify --in ./data/stage/plan.json
    # ... and so on
"""

import typer
from pathlib import Path
from rich.console import Console
import subprocess
import sys

app = typer.Typer(help="DWG2IFC Pipeline CLI - Convert CAD drawings to IFC models")
console = Console()

@app.command()
def ingest(
    input: str = typer.Option(..., "--in", help="Input DWG/DXF/PDF file"),
    output: str = typer.Option("./data/stage/", "--out", help="Output directory")
):
    """
    Step 1: Ingest and extract data from DWG/DXF/PDF files.
    """
    console.print("[cyan]Step 1: Ingestion and Extraction[/cyan]")
    
    input_path = Path(input)
    if not input_path.exists():
        console.print(f"[red]Error: Input file not found: {input}[/red]")
        raise typer.Exit(1)
    
    ext = input_path.suffix.lower()
    
    if ext == ".pdf":
        subprocess.run([sys.executable, "-m", "src.ingest.ocr_pdf", input, output], check=True)
    elif ext in [".dxf", ".dwg"]:
        # Convert if needed
        if ext == ".dwg":
            console.print("[yellow]DWG detected. Attempting conversion to DXF...[/yellow]")
            dxf_output = Path(output) / f"{input_path.stem}.dxf"
            subprocess.run([sys.executable, "-m", "src.ingest.convert", input, str(dxf_output)], check=True)
            input = str(dxf_output)
        
        # Extract
        subprocess.run([sys.executable, "-m", "src.ingest.extract", input, output], check=True)
    else:
        console.print(f"[red]Unsupported file format: {ext}[/red]")
        raise typer.Exit(1)
    
    console.print(f"[green]Ingestion complete. Output in {output}[/green]")

@app.command()
def classify(
    input: str = typer.Option(..., "--in", help="Input extracted JSON file"),
    output: str = typer.Option("./data/stage/", "--out", help="Output directory")
):
    """
    Step 2: Apply semantic classification to extracted entities.
    """
    console.print("[cyan]Step 2: Semantic Classification[/cyan]")
    subprocess.run([sys.executable, "-m", "src.semantics.classify", input, output], check=True)
    console.print(f"[green]Classification complete. Output in {output}[/green]")

@app.command()
def canonize(
    input: str = typer.Option(..., "--in", help="Input classified JSON file"),
    output: str = typer.Option("./data/out/", "--out", help="Output directory"),
    project_name: str = typer.Option("default-project", help="Project name")
):
    """
    Step 3: Build canonical JSON model.
    """
    console.print("[cyan]Step 3: Building Canonical Model[/cyan]")
    subprocess.run([sys.executable, "-m", "src.canon.build", input, output, "--project-name", project_name], check=True)
    console.print(f"[green]Canonical model created in {output}[/green]")

@app.command()
def rules(
    input: str = typer.Option("./data/out/canonical.json", "--in", help="Input canonical JSON file"),
    output: str = typer.Option("./data/out/", "--out", help="Output directory")
):
    """
    Step 4: Apply design rules and generate rules report.
    """
    console.print("[cyan]Step 4: Applying Design Rules[/cyan]")
    subprocess.run([sys.executable, "-m", "src.canon.rules", input, output], check=True)
    console.print(f"[green]Rules report generated in {output}[/green]")

@app.command()
def clash(
    input: str = typer.Option("./data/out/canonical.json", "--in", help="Input canonical JSON file"),
    output: str = typer.Option("./data/out/", "--out", help="Output directory")
):
    """
    Step 5: Detect spatial clashes.
    """
    console.print("[cyan]Step 5: Clash Detection[/cyan]")
    subprocess.run([sys.executable, "-m", "src.canon.clash", input, output], check=True)
    console.print(f"[green]Clash report generated in {output}[/green]")

@app.command()
def decide(
    input: str = typer.Option("./data/out/canonical.json", "--in", help="Input canonical JSON file"),
    output: str = typer.Option("./data/out/", "--out", help="Output directory")
):
    """
    Step 6: Use LLM with RAG to make design decisions.
    """
    console.print("[cyan]Step 6: LLM Decision Making (RAG)[/cyan]")
    console.print("[yellow]Note: Requires Ollama and Qdrant to be running[/yellow]")
    subprocess.run([sys.executable, "-m", "src.llm.decide", input, output], check=True)
    console.print(f"[green]LLM decisions saved to {output}[/green]")

@app.command()
def ifc(
    input: str = typer.Option("./data/out/canonical.json", "--in", help="Input canonical JSON file"),
    output: str = typer.Option("./data/out/model.ifc", "--out", help="Output IFC file")
):
    """
    Step 7: Generate IFC file.
    """
    console.print("[cyan]Step 7: IFC Generation[/cyan]")
    subprocess.run([sys.executable, "-m", "src.ifc.make_ifc", input, output], check=True)
    console.print(f"[green]IFC file created: {output}[/green]")

@app.command()
def fullrun(
    input: str = typer.Option(..., "--in", help="Input DWG/DXF/PDF file"),
    output: str = typer.Option("./data/out/", "--out", help="Output directory"),
    project_name: str = typer.Option("default-project", help="Project name"),
    skip_llm: bool = typer.Option(False, help="Skip LLM decision step")
):
    """
    Run the complete pipeline from input file to IFC output.
    """
    console.print("[bold cyan]═══════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]  DWG2IFC Full Pipeline Execution[/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════[/bold cyan]\n")
    
    input_path = Path(input)
    output_path = Path(output)
    stage_path = output_path / "stage"
    
    stage_path.mkdir(parents=True, exist_ok=True)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Step 1: Ingest
    console.print("\n[bold]Step 1/7: Ingestion[/bold]")
    ingest(input=input, output=str(stage_path))
    
    # Find the extracted JSON file
    extracted_file = stage_path / f"{input_path.stem}.json"
    
    # Step 2: Classify
    console.print("\n[bold]Step 2/7: Classification[/bold]")
    classify(input=str(extracted_file), output=str(stage_path))
    
    # Step 3: Canonize
    classified_file = stage_path / f"{input_path.stem}_classified.json"
    console.print("\n[bold]Step 3/7: Canonical Model[/bold]")
    canonize(input=str(classified_file), output=str(output_path), project_name=project_name)
    
    # Step 4: Rules
    console.print("\n[bold]Step 4/7: Design Rules[/bold]")
    rules(input=str(output_path / "canonical.json"), output=str(output_path))
    
    # Step 5: Clash Detection
    console.print("\n[bold]Step 5/7: Clash Detection[/bold]")
    clash(input=str(output_path / "canonical.json"), output=str(output_path))
    
    # Step 6: LLM (optional)
    if not skip_llm:
        console.print("\n[bold]Step 6/7: LLM Decisions[/bold]")
        try:
            decide(input=str(output_path / "canonical.json"), output=str(output_path))
        except Exception as e:
            console.print(f"[yellow]LLM step failed (skipping): {e}[/yellow]")
    else:
        console.print("\n[bold]Step 6/7: LLM Decisions[/bold] [yellow](skipped)[/yellow]")
    
    # Step 7: IFC Generation
    console.print("\n[bold]Step 7/7: IFC Generation[/bold]")
    ifc(input=str(output_path / "canonical.json"), output=str(output_path / "model.ifc"))
    
    # Summary
    console.print("\n[bold green]═══════════════════════════════════════[/bold green]")
    console.print("[bold green]  Pipeline Complete! [/bold green]")
    console.print("[bold green]═══════════════════════════════════════[/bold green]\n")
    console.print(f"[cyan]Output files in:[/cyan] {output_path}")
    console.print(f"  📄 canonical.json")
    console.print(f"  🏗️  model.ifc")
    console.print(f"  ⚠️  clashes.json")
    console.print(f"  📋 rules_report.json")
    if not skip_llm:
        console.print(f"  🤖 decisions.json")
    
    console.print(f"\n[cyan]To preview the IFC:[/cyan]")
    console.print(f"  python -m src.viewer.preview --file {output_path / 'model.ifc'}")

if __name__ == "__main__":
    app()
