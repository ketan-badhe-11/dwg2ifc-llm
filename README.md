# DWG2IFC-LLM

> 🏗️ **End-to-end pipeline to convert DWG/DXF/PDF drawings into IFC 3D models using AI**

This project provides a complete, **free-first** pipeline that transforms 2D CAD drawings (DWG/DXF/PDF) into industry-standard IFC (Industry Foundation Classes) models. It combines:

- **Python + IfcOpenShell** for IFC generation
- **Postgres/PostGIS** for spatial data management
- **Ollama + RAG** for AI-assisted design decisions
- **BlenderBIM** for 3D visualization

## ✨ Features

| Stage | Description | Tools |
|-------|-------------|-------|
| 📥 **Ingestion** | Extract geometry from DWG/DXF/PDF | ezdxf, PyMuPDF, pytesseract |
| 🏷️ **Classification** | Semantic labeling (beams, columns, etc.) | Rule-based + optional ML |
| 📋 **Canonical Model** | Structured JSON data model | Pydantic schemas |
| 🗄️ **Database** | Spatial indexing and storage | PostGIS, R-tree |
| ⚡ **Rules & Clashes** | Design validation and conflict detection | Shapely, spatial queries |
| 🤖 **LLM Integration** | RAG-based design assistance | Ollama, Qdrant |
| 🏗️ **IFC Generation** | Create standardized BIM models | IfcOpenShell |
| 👁️ **Visualization** | 3D preview and export | BlenderBIM, glTF |

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+** (via [Conda](https://docs.conda.io/en/latest/miniconda.html))
- **Docker** & **Docker Compose** ([Get Docker](https://www.docker.com/get-started))
- **Ollama** for local LLM ([Get Ollama](https://ollama.ai/))

### Installation

```powershell
# 1. Clone the repository
git clone https://github.com/yourusername/dwg2ifc-llm.git
cd dwg2ifc-llm

# 2. Create and activate Conda environment
conda env create -f environment.yml
conda activate dwg2ifc-llm

# Or use Make (if available)
make env

# 3. Start database services
docker-compose up -d
# Or: make up

# 4. Pull LLM model (optional, for AI features)
ollama pull mistral:7b
```

### Basic Usage

```powershell
# Run the complete pipeline
python -m src.main fullrun --in ./data/sample/plan.dxf --out ./data/out/

# Preview the generated IFC model
python -m src.viewer.preview --file ./data/out/model.ifc
```

### VS Code Tasks

Use the pre-configured tasks in `.vscode/tasks.json`:

- **Make env**: Set up Conda environment
- **Run DB**: Start Docker services
- **Index RAG**: Build vector database for LLM
- **Full Run**: Execute complete pipeline
- **Preview IFC**: Open generated model

Press `Ctrl+Shift+B` to run the default "Full Run" task.

## 📖 Pipeline Stages

### 1. Ingestion

Extract geometry from CAD files:

```powershell
# DXF extraction
python -m src.ingest.extract ./data/sample/plan.dxf ./data/stage/

# PDF OCR
python -m src.ingest.ocr_pdf ./data/sample/drawing.pdf ./data/stage/
```

### 2. Semantic Classification

Apply rules to classify entities:

```powershell
python -m src.semantics.classify ./data/stage/plan.json ./data/stage/
```

### 3. Canonical Model

Build structured data model:

```powershell
python -m src.canon.build ./data/stage/plan_classified.json ./data/out/
```

### 4. Rules & Clash Detection

```powershell
# Check design rules
python -m src.canon.rules ./data/out/canonical.json ./data/out/

# Detect clashes
python -m src.canon.clash ./data/out/canonical.json ./data/out/
```

### 5. LLM-Assisted Decisions

```powershell
# Index knowledge base
python -m src.llm.index

# Generate design decisions
python -m src.llm.decide ./data/out/canonical.json ./data/out/

# Export training corpus
python -m src.llm.export_jsonl
```

### 6. IFC Generation

```powershell
python -m src.ifc.make_ifc ./data/out/canonical.json ./data/out/model.ifc
```

## 🌐 API Server

Start the FastAPI server:

```powershell
python -m src.api.server
# Or: uvicorn src.api.server:app --reload
```

Access at: `http://localhost:8000/docs`

### API Endpoints

- `POST /upload` - Upload DWG/DXF/PDF file
- `GET /convert/{job_id}` - Check conversion status
- `GET /download/{job_id}/{file_type}` - Download results

## 🗂️ Project Structure

```
dwg2ifc-llm/
├── src/
│   ├── ingest/         # Data extraction (DWG, DXF, PDF)
│   ├── semantics/      # Classification rules
│   ├── canon/          # Canonical model & validation
│   ├── llm/            # RAG & fine-tuning
│   ├── ifc/            # IFC generation
│   ├── viewer/         # Preview tools
│   ├── api/            # FastAPI server
│   └── main.py         # CLI entrypoint
├── data/
│   ├── sample/         # Example input files
│   ├── stage/          # Intermediate processing
│   └── out/            # Final outputs
├── db/                 # Database initialization
├── models/             # Fine-tuned model adapters
├── docker-compose.yml  # Services configuration
├── environment.yml     # Conda dependencies
├── Makefile           # Convenience commands
└── README.md          # This file
```

## 🔧 Configuration

### Database Connection

Edit connection string in scripts or use environment variable:

```powershell
$env:DB_URL="postgresql://user:password@localhost:5432/dwg2ifc"
```

### LLM Model

Change model in commands:

```powershell
python -m src.llm.decide --ollama-model qwen2.5:3b
```

### Layer Mapping

Edit `src/semantics/classify.py` to customize layer-to-type mapping:

```python
LAYER_MAPPING = {
    "grid": "grid",
    "col": "column",
    "beam": "beam",
    "slab": "slab",
    # Add your conventions here
}
```

## 📊 Output Files

After running the pipeline, you'll find:

| File | Description |
|------|-------------|
| `canonical.json` | Structured model data |
| `model.ifc` | IFC file (opens in BlenderBIM, Revit, etc.) |
| `clashes.json` | Spatial conflict report |
| `rules_report.json` | Design rule violations |
| `decisions.json` | LLM-generated recommendations |
| `training_corpus.jsonl` | Dataset for fine-tuning |

## 🎯 Advanced Features

### Fine-Tuning the LLM

```powershell
python -m src.llm.finetune_lora --corpus ./data/out/training_corpus.jsonl
```

### B-Rep Geometry (OpenCASCADE)

```powershell
python -m src.ifc.solidify ./data/out/connection_plate.step
```

### Load Data to Database

```powershell
python -m src.canon.load_db ./data/out/canonical.json
```

## 🛠️ Troubleshooting

### Issue: DWG conversion fails

**Solution**: DWG format requires external tools. Use DXF directly or install [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter).

### Issue: Ollama not responding

**Solution**: Ensure Ollama is running:
```powershell
ollama serve
```

### Issue: pythonocc-core installation fails

**Solution**: This is optional. Skip B-Rep features or use:
```powershell
conda install -c conda-forge pythonocc-core
```

### Issue: BlenderBIM not found

**Solution**: Install Blender with BlenderBIM add-on from [blenderbim.org](https://blenderbim.org/)

## 🤝 Contributing

Contributions are welcome! Areas to improve:

- Additional CAD format support (Revit, ArchiCAD)
- ML-based entity detection (YOLOv8)
- Advanced IFC relationships
- Web-based viewer
- More structural design rules

## 📄 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

Built with:
- [IfcOpenShell](http://ifcopenshell.org/)
- [Ollama](https://ollama.ai/)
- [BlenderBIM](https://blenderbim.org/)
- [ezdxf](https://ezdxf.readthedocs.io/)
- [Shapely](https://shapely.readthedocs.io/)
- [FastAPI](https://fastapi.tiangolo.com/)

## 📞 Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/yourusername/dwg2ifc-llm/issues)
- Documentation: This README

---

**Made with ❤️ for the AEC industry**

```bash
make demo
```

This will:
1. Ingest the sample DXF file from `/data/sample`.
2. Run the full pipeline.
3. Produce the following outputs in `/data/out`:
    - `canonical.json`: The structured canonical model.
    - `model.ifc`: The final IFC model.
    - `clashes.json`: A log of any detected clashes.
    - `decisions.json`: Decisions made by the LLM.
    - `training_corpus.jsonl`: A dataset for optional fine-tuning.

### CLI

You can also run individual parts of the pipeline using the CLI:

```bash
python -m src.main --help
```

Example:
```bash
python -m src.main ingest --in ./data/sample/plan.dxf --out ./data/stage/
```

## Troubleshooting

- **Environment issues**: Ensure the conda environment is activated (`conda activate dwg2ifc-llm`).
- **Docker issues**: Check that Docker is running and the containers started successfully (`docker-compose ps`).
- **LLM issues**: Make sure Ollama is running and the model has been pulled.

## Swapping the LLM

To use a different LLM, update the model name in `src/llm/decide.py`. You can pull any model supported by Ollama.

## Adding New Files

To process your own files, drop them into the `/data/sample` directory and run the pipeline with the appropriate input file path.
