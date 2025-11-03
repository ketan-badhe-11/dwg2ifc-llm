import typer
import json
from pathlib import Path
from rich.console import Console
from typing import List, Dict, Any

console = Console()

def create_training_example(member: Dict[str, Any], 
                           llm_decision: Dict[str, Any],
                           validation: Dict[str, Any],
                           clashes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Creates a training example in the format for fine-tuning."""
    
    # Build the input text
    input_text = f"Design decision for {member.get('type', 'unknown')} member. "
    if member.get('attributes'):
        attrs = member['attributes']
        if attrs.get('length'):
            input_text += f"Length: {attrs['length']}mm. "
        if attrs.get('orientation'):
            input_text += f"Orientation: {attrs['orientation']}°. "
    
    # Build the expected output (the LLM decision)
    output_text = json.dumps(llm_decision)
    
    # Find related clashes
    member_clashes = [c for c in clashes if 
                     c.get('member_a_id') == member.get('id') or 
                     c.get('member_b_id') == member.get('id')]
    
    return {
        "input": input_text,
        "output": output_text,
        "member_id": member.get('id'),
        "member_type": member.get('type'),
        "validation_status": validation.get('valid', False),
        "warnings": validation.get('warnings', []),
        "clash_count": len(member_clashes),
        "tags": [member.get('type', 'unknown'), "structural_design"]
    }

def main(canonical_file: str = typer.Argument("./data/out/canonical.json", help="Canonical model JSON"),
         decisions_file: str = typer.Argument("./data/out/decisions.json", help="LLM decisions JSON"),
         clashes_file: str = typer.Argument("./data/out/clashes.json", help="Clashes JSON"),
         output_file: str = typer.Argument("./data/out/training_corpus.jsonl", help="Output JSONL file")):
    """
    Exports training corpus in JSONL format for LLM fine-tuning.
    """
    console.print("Building training corpus...")
    
    # Load files
    try:
        with open(canonical_file, 'r') as f:
            canonical = json.load(f)
        with open(decisions_file, 'r') as f:
            decisions = json.load(f)
        
        # Clashes file might not exist yet
        clashes = []
        if Path(clashes_file).exists():
            with open(clashes_file, 'r') as f:
                clash_data = json.load(f)
                clashes = clash_data.get('clashes', [])
    except FileNotFoundError as e:
        console.print(f"[red]Error: Required file not found: {e}[/red]")
        raise typer.Exit(1)
    except json.JSONDecodeError as e:
        console.print(f"[red]Error decoding JSON: {e}[/red]")
        raise typer.Exit(1)
    
    members = canonical.get('members', [])
    training_examples = []
    
    console.print(f"Processing {len(decisions)} decisions...")
    
    for decision_entry in decisions:
        member_id = decision_entry.get('member_id')
        
        # Find the corresponding member
        member = next((m for m in members if m.get('id') == member_id), None)
        if not member:
            continue
        
        example = create_training_example(
            member=member,
            llm_decision=decision_entry.get('llm_decision', {}),
            validation=decision_entry.get('validation', {}),
            clashes=clashes
        )
        training_examples.append(example)
    
    # Write JSONL file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        for example in training_examples:
            f.write(json.dumps(example) + '\n')
    
    console.print(f"[green]Exported {len(training_examples)} training examples to {output_file}[/green]")
    console.print(f"\n[cyan]Training corpus statistics:[/cyan]")
    console.print(f"  Total examples: {len(training_examples)}")
    
    # Count by member type
    type_counts = {}
    for ex in training_examples:
        mtype = ex.get('member_type', 'unknown')
        type_counts[mtype] = type_counts.get(mtype, 0) + 1
    
    for mtype, count in type_counts.items():
        console.print(f"  {mtype}: {count}")

if __name__ == "__main__":
    typer.run(main)
