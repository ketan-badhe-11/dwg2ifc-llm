"""
Optional: Fine-tune a small open model using LoRA/PEFT.

This script demonstrates how to fine-tune a model like Qwen2.5:3b or similar
on the exported training corpus using parameter-efficient fine-tuning (LoRA).

Requirements:
- transformers
- peft
- datasets
- torch

Usage:
    python -m src.llm.finetune_lora --corpus ./data/out/training_corpus.jsonl

The script will:
1. Load the base model
2. Apply LoRA adapters
3. Train on the corpus
4. Save the adapters to ./models/adapters/

Note: This is a template. Adjust hyperparameters based on your dataset size and compute resources.
"""

import typer
from pathlib import Path
from rich.console import Console
import json
import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer
)
from peft import LoraConfig, get_peft_model, TaskType
from datasets import Dataset

console = Console()

def load_corpus(corpus_file: str) -> Dataset:
    """Loads the JSONL corpus into a Hugging Face Dataset."""
    data = []
    with open(corpus_file, 'r') as f:
        for line in f:
            example = json.loads(line)
            # Format as instruction-following task
            text = f"<|im_start|>user\n{example['input']}<|im_end|>\n<|im_start|>assistant\n{example['output']}<|im_end|>"
            data.append({"text": text})
    
    return Dataset.from_list(data)

def main(corpus_file: str = typer.Argument("./data/out/training_corpus.jsonl", help="Training corpus JSONL"),
         model_name: str = typer.Option("Qwen/Qwen2.5-3B-Instruct", help="Base model name"),
         output_dir: str = typer.Option("./models/adapters/", help="Output directory for LoRA adapters"),
         epochs: int = typer.Option(3, help="Number of training epochs"),
         learning_rate: float = typer.Option(2e-4, help="Learning rate"),
         batch_size: int = typer.Option(4, help="Training batch size")):
    """
    Fine-tunes a small open model using LoRA on the training corpus.
    """
    console.print("[yellow]Note: This is a demonstration script. Fine-tuning requires significant compute resources.[/yellow]")
    console.print(f"Loading training corpus from {corpus_file}...")
    
    if not Path(corpus_file).exists():
        console.print(f"[red]Error: Corpus file not found at {corpus_file}[/red]")
        raise typer.Exit(1)
    
    dataset = load_corpus(corpus_file)
    console.print(f"[green]Loaded {len(dataset)} training examples[/green]")
    
    if len(dataset) < 10:
        console.print("[yellow]Warning: Dataset is very small. Fine-tuning may not be effective.[/yellow]")
    
    console.print(f"Loading base model: {model_name}...")
    
    # Load model and tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto",
        trust_remote_code=True
    )
    
    # Configure LoRA
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=16,  # LoRA rank
        lora_alpha=32,
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],  # Adjust based on model architecture
    )
    
    model = get_peft_model(model, lora_config)
    console.print("[green]LoRA adapters configured[/green]")
    model.print_trainable_parameters()
    
    # Tokenize dataset
    def tokenize_function(examples):
        return tokenizer(examples["text"], truncation=True, max_length=512)
    
    tokenized_dataset = dataset.map(tokenize_function, batched=True, remove_columns=["text"])
    
    # Training arguments
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        learning_rate=learning_rate,
        logging_steps=10,
        save_steps=100,
        save_total_limit=2,
        fp16=torch.cuda.is_available(),
        report_to="none"
    )
    
    # Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset,
        tokenizer=tokenizer
    )
    
    console.print("[cyan]Starting training...[/cyan]")
    trainer.train()
    
    # Save adapters
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(output_path)
    tokenizer.save_pretrained(output_path)
    
    console.print(f"[green]LoRA adapters saved to {output_path}[/green]")
    console.print("\n[cyan]To use the fine-tuned model:[/cyan]")
    console.print(f"1. Load the base model: {model_name}")
    console.print(f"2. Load the adapters from: {output_path}")
    console.print("3. Use PeftModel.from_pretrained() to combine them")

if __name__ == "__main__":
    typer.run(main)
