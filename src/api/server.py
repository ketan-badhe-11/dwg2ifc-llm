from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import shutil
import subprocess
import uuid
from rich.console import Console

console = Console()

app = FastAPI(
    title="DWG2IFC Pipeline API",
    description="API for converting DWG/DXF/PDF files to IFC models with AI-assisted design decisions",
    version="1.0.0"
)

# Enable CORS for web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("./data/uploads")
OUTPUT_DIR = Path("./data/out")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

@app.get("/")
async def root():
    """API root endpoint."""
    return {
        "message": "DWG2IFC Pipeline API",
        "version": "1.0.0",
        "endpoints": {
            "/upload": "POST - Upload DWG/DXF/PDF file",
            "/convert/{job_id}": "GET - Get conversion status and download results",
            "/health": "GET - Health check"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a DWG, DXF, or PDF file for processing.
    
    Returns a job ID for tracking the conversion.
    """
    # Validate file extension
    allowed_extensions = [".dwg", ".dxf", ".pdf"]
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    
    # Save uploaded file
    input_file = job_dir / file.filename
    with open(input_file, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    console.print(f"[green]File uploaded: {file.filename} (Job ID: {job_id})[/green]")
    
    # Start processing in background (simplified - in production, use Celery or similar)
    try:
        run_pipeline(job_id, str(input_file), file_ext)
        status = "completed"
    except Exception as e:
        console.print(f"[red]Pipeline error: {e}[/red]")
        status = "failed"
    
    return {
        "job_id": job_id,
        "filename": file.filename,
        "status": status,
        "message": "File uploaded and processing started"
    }

def run_pipeline(job_id: str, input_file: str, file_ext: str):
    """
    Runs the full pipeline for a given input file.
    This is a simplified version - in production, use async tasks.
    """
    output_dir = OUTPUT_DIR / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    
    console.print(f"[cyan]Running pipeline for job {job_id}...[/cyan]")
    
    # Step 1: Extract (DXF only for now)
    if file_ext == ".dxf":
        stage_dir = output_dir / "stage"
        stage_dir.mkdir(exist_ok=True)
        
        subprocess.run([
            "python", "-m", "src.ingest.extract",
            input_file,
            str(stage_dir)
        ], check=True)
        
        # Step 2: Classify
        extracted_file = stage_dir / f"{Path(input_file).stem}.json"
        subprocess.run([
            "python", "-m", "src.semantics.classify",
            str(extracted_file),
            str(stage_dir)
        ], check=True)
        
        # Step 3: Build canonical model
        classified_file = stage_dir / f"{Path(input_file).stem}_classified.json"
        subprocess.run([
            "python", "-m", "src.canon.build",
            str(classified_file),
            str(output_dir)
        ], check=True)
        
        # Step 4: Generate IFC
        canonical_file = output_dir / "canonical.json"
        ifc_file = output_dir / "model.ifc"
        subprocess.run([
            "python", "-m", "src.ifc.make_ifc",
            str(canonical_file),
            str(ifc_file)
        ], check=True)
        
        console.print(f"[green]Pipeline completed for job {job_id}[/green]")

@app.get("/convert/{job_id}")
async def get_conversion_result(job_id: str):
    """
    Get the conversion status and download results for a job.
    """
    job_output = OUTPUT_DIR / job_id
    
    if not job_output.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Check for output files
    ifc_file = job_output / "model.ifc"
    canonical_file = job_output / "canonical.json"
    clashes_file = job_output / "clashes.json"
    
    result = {
        "job_id": job_id,
        "status": "completed" if ifc_file.exists() else "processing",
        "files": {
            "ifc": str(ifc_file) if ifc_file.exists() else None,
            "canonical": str(canonical_file) if canonical_file.exists() else None,
            "clashes": str(clashes_file) if clashes_file.exists() else None,
        }
    }
    
    return result

@app.get("/download/{job_id}/{file_type}")
async def download_file(job_id: str, file_type: str):
    """
    Download a specific output file.
    
    file_type can be: ifc, canonical, clashes, decisions
    """
    job_output = OUTPUT_DIR / job_id
    
    file_map = {
        "ifc": "model.ifc",
        "canonical": "canonical.json",
        "clashes": "clashes.json",
        "decisions": "decisions.json"
    }
    
    if file_type not in file_map:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    file_path = job_output / file_map[file_type]
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=file_map[file_type],
        media_type="application/octet-stream"
    )

if __name__ == "__main__":
    import uvicorn
    console.print("[cyan]Starting DWG2IFC API server...[/cyan]")
    console.print("[green]Access at: http://localhost:8000[/green]")
    console.print("[green]API docs at: http://localhost:8000/docs[/green]")
    uvicorn.run(app, host="0.0.0.0", port=8000)
