import typer
import json
from pathlib import Path
from rich.console import Console
from .schema import CanonicalModel, Member
from typing import List, Dict, Any

console = Console()

class Rule:
    """Base class for design rules."""
    def __init__(self, name: str):
        self.name = name
    
    def check(self, member: Member) -> Dict[str, Any]:
        """Returns a dict with 'passed' bool and optional 'message'."""
        raise NotImplementedError

class MinLengthRule(Rule):
    """Checks if members meet minimum length requirements."""
    def __init__(self, min_length: float = 100.0):
        super().__init__("MinLength")
        self.min_length = min_length
    
    def check(self, member: Member) -> Dict[str, Any]:
        if member.attributes.length is None:
            return {"passed": True, "message": "No length attribute"}
        
        if member.attributes.length < self.min_length:
            return {
                "passed": False,
                "message": f"Member {member.id} has length {member.attributes.length:.2f}mm, below minimum {self.min_length}mm"
            }
        return {"passed": True}

class MaxSpanRule(Rule):
    """Checks if beam spans don't exceed maximum."""
    def __init__(self, max_span: float = 10000.0):
        super().__init__("MaxSpan")
        self.max_span = max_span
    
    def check(self, member: Member) -> Dict[str, Any]:
        if member.type != "beam":
            return {"passed": True}
        
        if member.attributes.length is None:
            return {"passed": True, "message": "No length attribute"}
        
        if member.attributes.length > self.max_span:
            return {
                "passed": False,
                "message": f"Beam {member.id} has span {member.attributes.length:.2f}mm, exceeds maximum {self.max_span}mm"
            }
        return {"passed": True}

class ColumnOrientationRule(Rule):
    """Checks if columns are roughly vertical (orientation close to 90 degrees)."""
    def __init__(self, tolerance: float = 10.0):
        super().__init__("ColumnOrientation")
        self.tolerance = tolerance
    
    def check(self, member: Member) -> Dict[str, Any]:
        if member.type != "column":
            return {"passed": True}
        
        if member.attributes.orientation is None:
            return {"passed": True, "message": "No orientation attribute"}
        
        # Check if orientation is close to 90 or -90 degrees (vertical)
        orientation = abs(member.attributes.orientation)
        if not (85 <= orientation <= 95 or orientation <= self.tolerance or orientation >= (180 - self.tolerance)):
            return {
                "passed": False,
                "message": f"Column {member.id} has orientation {member.attributes.orientation:.2f}°, not vertical"
            }
        return {"passed": True}

def apply_rules(model: CanonicalModel, rules: List[Rule]) -> List[Dict[str, Any]]:
    """Applies all rules to all members and collects violations."""
    violations = []
    
    for member in model.members:
        for rule in rules:
            result = rule.check(member)
            if not result["passed"]:
                violations.append({
                    "rule": rule.name,
                    "member_id": member.id,
                    "member_type": member.type,
                    "message": result.get("message", "Rule violation")
                })
    
    return violations

def main(input_file: str = typer.Argument("./data/out/canonical.json", help="Input canonical JSON file"),
         output_dir: str = typer.Argument("./data/out/", help="Output directory for rules report"),
         min_length: float = typer.Option(100.0, help="Minimum member length in mm"),
         max_span: float = typer.Option(10000.0, help="Maximum beam span in mm")):
    """
    Applies deterministic design rules to the canonical model.
    """
    console.print(f"Checking rules for {input_file}...")
    
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
            model = CanonicalModel.model_validate(data)
    except FileNotFoundError:
        console.print(f"[red]Error: Input file not found at {input_file}[/red]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error validating canonical model: {e}[/red]")
        raise typer.Exit(1)

    # Define rules
    rules = [
        MinLengthRule(min_length),
        MaxSpanRule(max_span),
        ColumnOrientationRule()
    ]
    
    violations = apply_rules(model, rules)
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    output_file = output_path / "rules_report.json"
    
    report = {
        "project": model.project.name,
        "total_members": len(model.members),
        "violations_count": len(violations),
        "violations": violations
    }
    
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    if violations:
        console.print(f"[yellow]Found {len(violations)} rule violations.[/yellow]")
    else:
        console.print("[green]All rules passed![/green]")
    
    console.print(f"[green]Rules report saved to {output_file}[/green]")

if __name__ == "__main__":
    typer.run(main)
