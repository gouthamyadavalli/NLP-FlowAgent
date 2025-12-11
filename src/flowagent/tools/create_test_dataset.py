#!/usr/bin/env python3
"""
Script to create a dedicated test dataset.
Samples random entries from the input dataset and generates 'ground truth' flows using Gemini 2.5 Flash.
"""

import argparse
import os
import json
import random
import time
from typing import List, Dict
from dotenv import load_dotenv
from google import genai

def load_input_data(input_file: str) -> List[Dict]:
    with open(input_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def generate_ground_truth(client: genai.Client, user_summary: str) -> List[str]:
    prompt = f"""
    You are an expert AI agent architect.
    Generate 3-4 distinct, specific, and realistic natural language instructions (flows) that a user might give to an agent to perform tasks based on this summary:
    "{user_summary}"
    
    Return ONLY a JSON array of strings. Example:
    ["Find flights to NY", "Search for hotels in Paris"]
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = response.text.strip()
        # Clean markdown
        if text.startswith('```json'): text = text[7:]
        if text.startswith('```'): text = text[3:]
        if text.endswith('```'): text = text[:-3]
        return json.loads(text.strip())
    except Exception as e:
        print(f"Error generating ground truth: {e}")
        return []

def main():
    parser = argparse.ArgumentParser(description='Create Test Dataset')
    parser.add_argument('--input-file', type=str, default='data/raw/mind2web_input_dataset.json')
    parser.add_argument('--output-file', type=str, default='data/processed/evaluation/test_dataset.json')
    parser.add_argument('--sample-size', type=int, default=20, help='Number of test examples to create')
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key:
        print("Error: GOOGLE_API_KEY not found")
        return

    client = genai.Client(api_key=api_key)

    if not os.path.exists(args.input_file):
        print(f"Input file not found: {args.input_file}")
        return

    data = load_input_data(args.input_file)
    
    # Random sample
    sample = random.sample(data, min(args.sample_size, len(data)))
    
    test_dataset = []
    print(f"Generating test dataset with {len(sample)} examples...")

    for i, entry in enumerate(sample):
        print(f"Processing {i+1}/{len(sample)}: {entry.get('website', 'Unknown')}")
        flows = generate_ground_truth(client, entry['user_summary'])
        
        if flows:
            test_dataset.append({
                **entry,
                "flows": flows
            })
        time.sleep(1) # Rate limit

    with open(args.output_file, 'w') as f:
        json.dump(test_dataset, f, indent=2)
    
    print(f"Test dataset saved to {args.output_file}")

if __name__ == '__main__':
    main()
