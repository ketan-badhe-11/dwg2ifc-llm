import typer
from pathlib import Path
from rich.console import Console
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer
import json
import uuid

console = Console()

# Sample rule documents for RAG
RULE_DOCUMENTS = [
    {
        "id": "rule_001",
        "text": "Steel beams in structural applications should have a minimum span-to-depth ratio of 15:1 for deflection control.",
        "category": "structural_rules"
    },
    {
        "id": "rule_002",
        "text": "Columns should be checked for buckling. The slenderness ratio (effective length / radius of gyration) should not exceed 200 for compression members.",
        "category": "structural_rules"
    },
    {
        "id": "rule_003",
        "text": "Connection bolts should have minimum edge distance of 1.5 times the bolt diameter.",
        "category": "connection_rules"
    },
    {
        "id": "rule_004",
        "text": "Typical steel column profiles include W-shapes (wide flange), HSS (hollow structural sections), and built-up sections.",
        "category": "profiles"
    },
    {
        "id": "rule_005",
        "text": "Beam-to-column connections can be classified as simple (shear only), moment (resisting rotation), or semi-rigid.",
        "category": "connections"
    },
    {
        "id": "rule_006",
        "text": "Floor slabs in steel structures typically use composite metal deck with concrete, or precast concrete planks.",
        "category": "slabs"
    }
]

def create_collection(client: QdrantClient, collection_name: str, vector_size: int):
    """Creates or recreates a Qdrant collection."""
    try:
        client.delete_collection(collection_name=collection_name)
        console.print(f"[yellow]Deleted existing collection: {collection_name}[/yellow]")
    except:
        pass
    
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE)
    )
    console.print(f"[green]Created collection: {collection_name}[/green]")

def index_documents(client: QdrantClient, collection_name: str, documents: list, model: SentenceTransformer):
    """Indexes documents into Qdrant."""
    points = []
    
    for doc in documents:
        # Generate embedding
        embedding = model.encode(doc["text"]).tolist()
        
        point = models.PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "doc_id": doc["id"],
                "text": doc["text"],
                "category": doc["category"]
            }
        )
        points.append(point)
    
    client.upsert(collection_name=collection_name, points=points)
    console.print(f"[green]Indexed {len(points)} documents[/green]")

def main(qdrant_url: str = typer.Option("http://localhost:6333", help="Qdrant server URL"),
         collection_name: str = typer.Option("structural_rules", help="Collection name"),
         model_name: str = typer.Option("all-MiniLM-L6-v2", help="Sentence transformer model"),
         custom_docs_file: str = typer.Option("", help="Path to custom documents JSON file")):
    """
    Builds a Qdrant vector index from rule documents for RAG.
    """
    console.print("Initializing RAG index...")
    
    # Load embedding model
    console.print(f"Loading embedding model: {model_name}...")
    model = SentenceTransformer(model_name)
    vector_size = model.get_sentence_embedding_dimension()
    
    # Connect to Qdrant
    console.print(f"Connecting to Qdrant at {qdrant_url}...")
    client = QdrantClient(url=qdrant_url)
    
    # Create collection
    create_collection(client, collection_name, vector_size)
    
    # Load documents
    documents = RULE_DOCUMENTS.copy()
    
    if custom_docs_file and Path(custom_docs_file).exists():
        console.print(f"Loading custom documents from {custom_docs_file}...")
        with open(custom_docs_file, 'r') as f:
            custom_docs = json.load(f)
            documents.extend(custom_docs)
    
    # Index documents
    index_documents(client, collection_name, documents, model)
    
    console.print(f"[green]Successfully indexed {len(documents)} documents to Qdrant![/green]")

if __name__ == "__main__":
    typer.run(main)
