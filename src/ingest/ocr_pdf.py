import pytesseract
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer, LTChar, LAParams
from PIL import Image
import cv2
import numpy as np
from pathlib import Path
import typer
import json
from shapely.geometry import Point, box
import fitz  # PyMuPDF
import io
from rich.console import Console

app = typer.Typer()
console = Console()

def ocr_image(image_path: Path, tesseract_cmd: str = None):
    """Performs OCR on an image and returns text with bounding boxes."""
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    
    image = Image.open(image_path)
    ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    
    return ocr_data

def extract_text_and_geometry_from_pdf(pdf_path: Path):
    """Extracts text and vector graphics from a PDF."""
    text_elements = []
    vector_elements = [] # Placeholder for vector extraction logic

    laparams = LAParams(line_margin=0.5, boxes_flow=0.5)
    for page_layout in extract_pages(pdf_path, laparams=laparams):
        height = page_layout.height
        for element in page_layout:
            if isinstance(element, LTTextContainer):
                # PDF coordinates have origin at bottom-left, so we flip y
                x0, y0, x1, y1 = element.bbox
                text_elements.append({
                    "text": element.get_text().strip(),
                    "bbox": [x0, height - y1, x1, height - y0] # Flipped y-coordinates
                })

    # Vector extraction would be more complex, possibly using a different library
    # or converting PDF to an image and then vectorizing.
    # For now, we focus on text.

    return text_elements, vector_elements

def associate_text_to_geometry(text_elements, geo_elements):
    """Associates OCR'd text to the nearest geometric elements."""
    # This is a simplified association logic. A more robust implementation
    # would consider proximity, alignment, and context.
    for text in text_elements:
        text_bbox = box(*text['bbox'])
        text_center = text_bbox.centroid
        
        nearest_geo = min(
            geo_elements,
            key=lambda geo: text_center.distance(Point(geo['geometry']['coordinates'])) # Simplified distance
        )
        
        if 'properties' not in nearest_geo:
            nearest_geo['properties'] = {}
        if 'associated_text' not in nearest_geo['properties']:
            nearest_geo['properties']['associated_text'] = []
        
        nearest_geo['properties']['associated_text'].append(text['text'])

    return geo_elements

def ocr_page(page, pnum):
    """Extract text and image-based text from a single PDF page."""
    page_data = []
    
    # 1. Extract vector text first
    text_instances = page.get_text("dict")["blocks"]
    for inst in text_instances:
        if inst['type'] == 0: # text block
            for line in inst['lines']:
                for span in line['spans']:
                    page_data.append({
                        "type": "text",
                        "text": span["text"],
                        "bbox": span["bbox"],
                        "page": pnum
                    })

    # 2. Extract raster images and OCR them
    image_list = page.get_images(full=True)
    for img_index, img in enumerate(image_list):
        xref = img[0]
        base_image = page.parent.extract_image(xref)
        image_bytes = base_image["image"]
        
        try:
            pil_image = Image.open(io.BytesIO(image_bytes))
            ocr_data = pytesseract.image_to_data(pil_image, output_type=pytesseract.Output.DICT)
            
            n_boxes = len(ocr_data['level'])
            for i in range(n_boxes):
                if ocr_data['text'][i].strip():
                    (x, y, w, h) = (ocr_data['left'][i], ocr_data['top'][i], ocr_data['width'][i], ocr_data['height'][i])
                    # Note: These coordinates are relative to the image, not the page.
                    # A more advanced implementation would transform these back to page coordinates.
                    page_data.append({
                        "type": "ocr_text",
                        "text": ocr_data['text'][i],
                        "bbox_img": [x, y, x + w, y + h],
                        "page": pnum,
                        "image_index": img_index
                    })
        except Exception as e:
            console.print(f"[yellow]Could not OCR image {img_index} on page {pnum}: {e}[/yellow]")
            
    return page_data

@app.command()
def ocr_pdf(
    input_path: Path = typer.Option(..., "--in", help="Input PDF file path"),
    output_dir: Path = typer.Option(..., "--out", help="Output directory for JSON"),
    rasterize: bool = typer.Option(False, help="Rasterize PDF and use OCR instead of text extraction.")
):
    """
    Extracts text and geometry from a PDF, associating text with nearby elements.
    """
    if not input_path.exists():
        print(f"Error: Input file not found at {input_path}")
        raise typer.Exit(code=1)

    output_dir.mkdir(parents=True, exist_ok=True)

    if rasterize:
        # Placeholder for rasterization logic (e.g., using pdf2image)
        print("Rasterization and image-based OCR is not fully implemented yet.")
        # 1. Convert PDF to image
        # 2. Perform OCR on the image
        # 3. Detect vector graphics (e.g., with OpenCV)
        # 4. Associate text and geometry
        raise typer.Exit()
    else:
        all_data = []
    
        try:
            doc = fitz.open(input_path)
        except Exception as e:
            console.print(f"[red]Failed to open PDF {input_path}: {e}[/red]")
            raise typer.Exit(1)
            
        for pnum, page in enumerate(doc):
            console.print(f"Processing page {pnum + 1}/{len(doc)}...")
            page_data = ocr_page(page, pnum)
            all_data.extend(page_data)
            
        output_path = output_dir / f"{input_path.stem}_pdf_extract.json"
        with open(output_path, 'w') as f:
            json.dump(all_data, f, indent=2)
            
        console.print(f"[green]Successfully extracted data from PDF to {output_path}[/green]")

if __name__ == "__main__":
    app()
