#!/usr/bin/env python3
"""
Script to run inference using a fine-tuned Gemini model on Vertex AI.

Usage:
    python scripts/run_inference.py --project-id YOUR_PROJECT_ID --model-name projects/.../models/... --prompt "The user wants..."

    OR to test with a file:
    python scripts/run_inference.py --project-id YOUR_PROJECT_ID --model-name ... --input-file data/mind2web/synthetic_flows.json --limit 5
"""

import argparse
import os
import json
import logging
from typing import List, Dict, Any
from dotenv import load_dotenv

import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def run_inference(project_id: str, model_name: str, prompt: str, temperature: float = 0.2):
    """Generates content using the fine-tuned model."""
    
    # Initialize Vertex AI
    location = 'us-central1' # Make sure this matches your tuning job location
    vertexai.init(project=project_id, location=location)
    
    logger.info(f"Loading model: {model_name}")
    model = GenerativeModel(model_name)
    
    generation_config = GenerationConfig(
        temperature=temperature,
        max_output_tokens=1024,
    )
    
    logger.info(f"Generating response for prompt: {prompt[:50]}...")
    
    # The prompt structure should match training:
    # "Generate user interaction flows for an agent with this capability: {user_summary}"
    full_prompt = f"Generate user interaction flows for an agent with this capability: {prompt}"
    
    try:
        response = model.generate_content(
            full_prompt,
            generation_config=generation_config
        )
        return response.text
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description='Run inference on Fine-tuned Gemini')
    parser.add_argument('--project-id', type=str, default='flowagent-479123', help='Google Cloud Project ID')
    parser.add_argument('--model-name', type=str, required=True, help='Tuned Model Resource Name (e.g., projects/123/locations/us-central1/models/456)')
    parser.add_argument('--prompt', type=str, help='Single user summary to test')
    parser.add_argument('--input-file', type=str, help='Path to JSON input file to test multiple entries')
    parser.add_argument('--limit', type=int, default=3, help='Number of entries to test from file')
    
    args = parser.parse_args()
    
    if args.prompt:
        # Single prompt mode
        result = run_inference(args.project_id, args.model_name, args.prompt)
        print("\n--- Input Summary ---")
        print(args.prompt)
        print("\n--- Generated Flows ---")
        print(result)
        
    elif args.input_file:
        # Batch mode from file
        if not os.path.exists(args.input_file):
            logger.error(f"Input file not found: {args.input_file}")
            return
            
        with open(args.input_file, 'r') as f:
            data = json.load(f)
            
        test_entries = data[:args.limit]
        
        print(f"\nRunning inference on {len(test_entries)} examples...\n")
        
        for i, entry in enumerate(test_entries):
            user_summary = entry.get('user_summary', '')
            if not user_summary:
                continue
                
            print(f"--- Example {i+1} ---")
            print(f"Input: {user_summary}")
            
            result = run_inference(args.project_id, args.model_name, user_summary)
            print(f"Output:\n{result}\n")
            print("-" * 50)
            
    else:
        logger.error("Please provide either --prompt or --input-file")

if __name__ == '__main__':
    main()
