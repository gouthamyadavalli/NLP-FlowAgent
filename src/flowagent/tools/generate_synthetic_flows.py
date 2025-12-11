#!/usr/bin/env python3
"""
Script to generate synthetic flow instructions from user summaries using Gemini 2.0 Flash.
"""

import json
import os
import time
import argparse
from typing import List, Dict
from dotenv import load_dotenv
from google import genai
from google.genai import types

def load_input_data(input_file: str, limit: int = None) -> List[Dict]:
    """Load input data from JSON file"""
    print(f"Loading data from: {input_file}")
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if limit:
        data = data[:limit]
    
    print(f"Loaded {len(data)} entries")
    return data

def create_batch_prompt(entries: List[Dict]) -> str:
    """Create a prompt for batch processing"""
    prompt = """You are an expert AI agent architect. Your goal is to generate realistic, executable user instructions for an AI agent based on a high-level capability summary.

For each entry below, generate 3-4 distinct, specific, and realistic natural language instructions that a user might give to an agent to perform tasks on the specified website.

### Guidelines:
1.  **Variety**: Ensure the instructions cover different aspects of the capability (e.g., different search criteria, different filters, different end goals).
2.  **Realism**: Use specific, realistic parameters (e.g., specific cities, dates, items, names).
3.  **Format**: Return a JSON array where each object contains the `entry_number` and a list of `flows`.

### Example:

**Input Summary:**
"The user wants to build an agent that can search for and retrieve flight availability on Expedia based on destination, date, and passenger count."

**Output Flows:**
[
  "Find a round-trip flight from New York to London for 2 adults departing on June 15th and returning June 22nd.",
  "Search for one-way flights from San Francisco to Tokyo on October 10th.",
  "Check flight availability from Chicago to Miami for a family of 4 next weekend."
]

---

Here are the entries to process:

"""
    
    for i, entry in enumerate(entries, 1):
        prompt += f"""
Entry {i}:
Website: {entry['website']}
Domain: {entry['domain']}
User Summary: {entry['user_summary']}

"""
    
    prompt += """
Please respond with a JSON array containing objects with the following structure:
[
  {
    "entry_number": 1,
    "flows": [
      "Instruction 1...",
      "Instruction 2...",
      "Instruction 3..."
    ]
  },
  ...
]

Make sure to return valid JSON only, no additional text."""
    
    return prompt

def process_batch(client: genai.Client, entries: List[Dict], batch_num: int, max_retries: int = 3) -> List[List[str]]:
    """Process a batch of entries"""
    print(f"Processing batch {batch_num} ({len(entries)} entries)...")
    
    prompt = create_batch_prompt(entries)
    
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            response_text = response.text.strip()
            
            # Clean up markdown
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse JSON
            results_data = json.loads(response_text)
            
            # Sort and extract
            flows_list = [item['flows'] for item in sorted(results_data, key=lambda x: x['entry_number'])]
            
            if len(flows_list) != len(entries):
                raise ValueError(f"Expected {len(entries)} results, got {len(flows_list)}")
                
            print(f"✓ Batch {batch_num} completed successfully")
            return flows_list
            
        except Exception as e:
            print(f"✗ Error processing batch {batch_num} (Attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                wait_time = (2 ** attempt) * 5
                time.sleep(wait_time)
            else:
                raise

def main():
    parser = argparse.ArgumentParser(description='Generate synthetic flows from user summaries')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of entries')
    parser.add_argument('--batch-size', type=int, default=10, help='Batch size')
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key:
        print("Error: GOOGLE_API_KEY not found")
        return

    # Paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    input_file = os.path.join(project_root, 'data', 'mind2web', 'mind2web_input_dataset.json')
    output_file = os.path.join(project_root, 'data', 'mind2web', 'synthetic_flows.json')

    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        return

    # Load data
    data = load_input_data(input_file, limit=args.limit)
    
    # Initialize client
    client = genai.Client(api_key=api_key)
    
    results = []
    total_batches = (len(data) + args.batch_size - 1) // args.batch_size
    
    print(f"\nProcessing {len(data)} entries in {total_batches} batches...")
    
    for i in range(0, len(data), args.batch_size):
        batch = data[i:i + args.batch_size]
        batch_num = (i // args.batch_size) + 1
        
        try:
            batch_flows = process_batch(client, batch, batch_num)
            
            for entry, flows in zip(batch, batch_flows):
                results.append({
                    **entry,
                    "flows": flows
                })
                
            # Rate limiting
            if i + args.batch_size < len(data):
                time.sleep(2)
                
        except Exception as e:
            print(f"Failed to process batch {batch_num}: {e}")
            break
            
    # Save results
    if results:
        print(f"\nSaving {len(results)} entries to: {output_file}")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print("Done!")

if __name__ == "__main__":
    main()
