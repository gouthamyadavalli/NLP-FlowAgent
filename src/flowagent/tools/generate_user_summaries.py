#!/usr/bin/env python3
"""
Script to generate user summaries for Mind2Web dataset using Gemini 2.5 Flash.
Processes the first 200 entries in batches of 20.
"""

import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from typing import List, Dict
import time


def load_extracted_data(input_file: str, limit: int = 200) -> List[Dict]:
    """Load the first N entries from extracted_fields.json"""
    print(f"Loading data from: {input_file}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    limited_data = data[:limit]
    print(f"Loaded {len(limited_data)} entries")
    return limited_data


def create_batch_prompt(entries: List[Dict]) -> str:
    """Create a prompt for batch processing multiple entries"""
    prompt = """You are an expert AI agent architect. Your goal is to analyze user interaction flows on websites and describe the *general capability* that an agent would need to perform such tasks.

For each flow description below, generate a `user_summary` that describes the high-level agent capability.

### Guidelines:
1.  **Focus on the Website's Utility**: Don't just repeat the specific task (e.g., "buy a ticket to London"). Instead, describe the *general* ability to interact with that site's core features (e.g., "search for and book flights on Expedia").
2.  **Format**: Start with "The user wants to build an agent that can..."
3.  **Specificity**: Mention the website name and the key actions (searching, filtering, booking, extracting data).

### Examples:

**Bad Summary:**
"The user wants to build an agent that searches for a flight to London on April 5th."
*(Critique: Too specific to one instance. Doesn't describe the general tool capability.)*

**Good Summary:**
"The user wants to build an agent that can search for and retrieve flight availability on Expedia based on destination, date, and passenger count."
*(Critique: Describes the reusable skill.)*

**Bad Summary:**
"The user wants to build an agent that clicks the 'contact us' button."
*(Critique: Too low-level. Misses the user intent.)*

**Good Summary:**
"The user wants to build an agent that can navigate to the support section of the Enterprise website and locate contact information."

---

Here are the entries to process:

"""
    
    for i, entry in enumerate(entries, 1):
        prompt += f"""
Entry {i}:
Website: {entry['website']}
Domain: {entry['domain']}
Subdomain: {entry['subdomain']}
Flow Description: {entry['flow_description']}

"""
    
    prompt += """
Please respond with a JSON array containing objects with the following structure:
[
  {
    "entry_number": 1,
    "user_summary": "The user wants to build an agent that..."
  },
  ...
]

Make sure to return valid JSON only, no additional text."""
    
    return prompt


def process_batch_with_gemini(client: genai.Client, entries: List[Dict], batch_num: int, max_retries: int = 3) -> List[str]:
    """Process a batch of entries using Gemini API with retry logic"""
    print(f"Processing batch {batch_num} ({len(entries)} entries)...")
    
    prompt = create_batch_prompt(entries)
    
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse the JSON response
            summaries_data = json.loads(response_text)
            
            # Extract summaries in order
            summaries = [item['user_summary'] for item in sorted(summaries_data, key=lambda x: x['entry_number'])]
            
            print(f"✓ Batch {batch_num} completed successfully")
            return summaries
            
        except json.JSONDecodeError as e:
            print(f"✗ JSON parsing error in batch {batch_num}: {e}")
            print(f"Response text: {response_text[:500]}...")
            raise
        except Exception as e:
            error_msg = str(e)
            if '429' in error_msg or 'quota' in error_msg.lower():
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 20  # Exponential backoff: 20s, 40s, 80s
                    print(f"⚠ Rate limit hit. Waiting {wait_time}s before retry {attempt + 2}/{max_retries}...")
                    time.sleep(wait_time)
                    continue
            print(f"✗ Error processing batch {batch_num}: {e}")
            raise
    
    raise Exception(f"Failed to process batch {batch_num} after {max_retries} attempts")


def generate_summaries(entries: List[Dict], api_key: str, batch_size: int = 20) -> List[Dict]:
    """Generate user summaries for all entries using Gemini API"""
    
    # Configure Gemini Client
    client = genai.Client(api_key=api_key)
    
    results = []
    total_batches = (len(entries) + batch_size - 1) // batch_size
    
    print(f"\nProcessing {len(entries)} entries in {total_batches} batches of {batch_size}")
    print("=" * 60)
    
    for i in range(0, len(entries), batch_size):
        batch = entries[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        
        try:
            summaries = process_batch_with_gemini(client, batch, batch_num)
            
            # Combine entries with their summaries
            for entry, summary in zip(batch, summaries):
                results.append({
                    'website': entry['website'],
                    'domain': entry['domain'],
                    'subdomain': entry['subdomain'],
                    'user_summary': summary
                })
            
            # Rate limiting - wait a bit between batches
            if i + batch_size < len(entries):
                time.sleep(2)
                
        except Exception as e:
            print(f"Failed to process batch {batch_num}. Stopping.")
            print(f"Error: {e}")
            break
    
    print("=" * 60)
    print(f"Successfully processed {len(results)} entries")
    
    return results


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate user summaries for Mind2Web dataset')
    parser.add_argument('--limit', type=int, default=200, help='Number of entries to process (default: 200)')
    parser.add_argument('--batch-size', type=int, default=20, help='Batch size for LLM calls (default: 20)')
    
    args = parser.parse_args()

    # Load environment variables
    load_dotenv()
    api_key = os.getenv('GOOGLE_API_KEY')
    
    if not api_key:
        print("Error: GOOGLE_API_KEY not found in .env file")
        return
    
    # Define paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    
    input_file = os.path.join(project_root, 'data', 'mind2web', 'extracted_fields.json')
    output_file = os.path.join(project_root, 'data', 'mind2web', 'mind2web_input_dataset.json')
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        return
    
    # Load data
    entries = load_extracted_data(input_file, limit=args.limit)
    
    # Generate summaries
    results = generate_summaries(entries, api_key, batch_size=args.batch_size)
    
    # Save results
    if results:
        print(f"\nSaving results to: {output_file}")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Successfully saved {len(results)} entries!")
        print(f"\nOutput file: {output_file}")
    else:
        print("No results to save.")


if __name__ == '__main__':
    main()
