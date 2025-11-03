import typer
import json
from pathlib import Path
from rich.console import Console
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
import requests
from typing import List, Dict, Any

console = Console()

FEW_SHOT_EXAMPLES = """
Example 1:
Input: {"type": "column", "length": 3500, "layer": "structural_columns"}
Output: {"profile": "W14x90", "material": "A992 Steel", "reasoning": "Standard column for 3.5m height"}

Example 2:
Input: {"type": "beam", "length": 8000, "layer": "floor_beams"}
Output: {"profile": "W21x62", "material": "A992 Steel", "reasoning": "Adequate for 8m span with typical floor loads"}
"""

def retrieve_context(client: QdrantClient, collection_name: str, query: str, model: SentenceTransformer, top_k: int = 3) -> List[Dict[str, Any]]:
    """Retrieves relevant context from Qdrant."""
    query_vector = model.encode(query).tolist()
    
    search_results = client.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=top_k
    )
    
    contexts = []
    for result in search_results:
        contexts.append({
            "text": result.payload["text"],
            "category": result.payload["category"],
            "score": result.score
        })
    
    return contexts

def build_prompt(member: Dict[str, Any], context: List[Dict[str, Any]]) -> str:
    """Builds a prompt for the LLM with retrieved context."""
    context_text = "\n".join([f"- {c['text']}" for c in context])
    
    prompt = f"""You are a structural engineering assistant. Based on the following rules and context, provide a JSON decision for the structural member.

Relevant Rules:
{context_text}

{FEW_SHOT_EXAMPLES}

Now, provide a decision for this member:
Input: {json.dumps(member)}

Provide your output as a valid JSON object with keys: profile, material, reasoning.
Output:"""
    
    return prompt

def call_ollama(prompt: str, model: str = "mistral:7b", url: str = "http://localhost:11434") -> str:
    """Calls Ollama API for inference."""
    try:
        response = requests.post(
            f"{url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("response", "")
    except Exception as e:
        console.print(f"[red]Error calling Ollama: {e}[/red]")
        return "{}"

def validate_decision(decision: Dict[str, Any], member: Dict[str, Any]) -> Dict[str, Any]:
    """Validates and enriches the LLM decision."""
    validation = {
        "valid": True,
        "warnings": [],
        "enriched_decision": decision.copy()
    }
    
    # Basic validation
    required_keys = ["profile", "material", "reasoning"]
    for key in required_keys:
        if key not in decision:
            validation["valid"] = False
            validation["warnings"].append(f"Missing required key: {key}")
    
    # Add validation checks based on member type
    if member.get("type") == "beam" and member.get("length", 0) > 12000:
        validation["warnings"].append("Beam span exceeds typical limits, consider additional support")
    
    return validation

def main(input_file: str = typer.Argument("./data/out/canonical.json", help="Input canonical JSON file"),
         output_dir: str = typer.Argument("./data/out/", help="Output directory for decisions"),
         qdrant_url: str = typer.Option("http://localhost:6333", help="Qdrant server URL"),
         collection_name: str = typer.Option("structural_rules", help="Collection name"),
         ollama_url: str = typer.Option("http://localhost:11434", help="Ollama server URL"),
         ollama_model: str = typer.Option("mistral:7b", help="Ollama model name"),
         embedding_model: str = typer.Option("all-MiniLM-L6-v2", help="Sentence transformer model")):
    """
    Uses RAG + local LLM to make design decisions for structural members.
    """
    console.print("Initializing LLM decision module...")
    
    # Load canonical model
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        console.print(f"[red]Error: Input file not found at {input_file}[/red]")
        raise typer.Exit(1)
    
    # Initialize clients
    console.print("Connecting to Qdrant...")
    qdrant_client = QdrantClient(url=qdrant_url)
    
    console.print(f"Loading embedding model: {embedding_model}...")
    embedder = SentenceTransformer(embedding_model)
    
    decisions = []
    members = data.get("members", [])
    
    console.print(f"Processing {len(members)} members...")
    
    for i, member in enumerate(members):
        console.print(f"[cyan]Member {i+1}/{len(members)}: {member.get('type', 'unknown')}[/cyan]")
        
        # Retrieve relevant context
        query = f"{member.get('type')} {member.get('attributes', {})}"
        context = retrieve_context(qdrant_client, collection_name, query, embedder)
        
        # Build prompt and call LLM
        prompt = build_prompt(member, context)
        llm_output = call_ollama(prompt, ollama_model, ollama_url)
        
        try:
            decision = json.loads(llm_output)
        except json.JSONDecodeError:
            console.print(f"[yellow]Could not parse LLM output for member {member.get('id')}[/yellow]")
            decision = {"profile": "unknown", "material": "unknown", "reasoning": "LLM output error"}
        
        # Validate decision
        validation = validate_decision(decision, member)
        
        decisions.append({
            "member_id": member.get("id"),
            "member_type": member.get("type"),
            "retrieved_context": context,
            "llm_decision": decision,
            "validation": validation
        })
    
    # Save decisions
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    output_file = output_path / "decisions.json"
    
    with open(output_file, 'w') as f:
        json.dump(decisions, f, indent=2)
    
    console.print(f"[green]Decisions saved to {output_file}[/green]")

if __name__ == "__main__":
    typer.run(main)
