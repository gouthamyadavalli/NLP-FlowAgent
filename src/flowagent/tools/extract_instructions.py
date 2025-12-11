#!/usr/bin/env python3
"""
Extract Instructions for Browser-Use

Reads canonical flow JSONL and extracts natural language instructions (flow_description).
Saves them as a JSON list of strings, ready to be fed into browser-use agents.
"""

import json
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='Extract instructions from canonical flows')
    parser.add_argument('--input', '-i', required=True, help='Input canonical JSONL file')
    parser.add_argument('--output', '-o', required=True, help='Output JSON file for instructions')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    output_path = Path(args.output)
    
    if not input_path.exists():
        print(f"❌ Error: Input file not found: {input_path}")
        return
    
    instructions = []
    
    print(f"📂 Reading flows from: {input_path}")
    with input_path.open('r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                flow = json.loads(line)
                if 'flow_description' in flow:
                    instructions.append({
                        'id': flow.get('id'),
                        'instruction': flow['flow_description'],
                        'website': flow.get('metadata', {}).get('website', 'unknown')
                    })
            except json.JSONDecodeError:
                continue
                
    print(f"✅ Extracted {len(instructions)} instructions")
    
    # Save to JSON
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w', encoding='utf-8') as f:
        json.dump(instructions, f, indent=2, ensure_ascii=False)
        
    print(f"💾 Saved to: {output_path}")
    
    # Print first few examples
    print("\n📝 Examples:")
    for i, item in enumerate(instructions[:3]):
        print(f"{i+1}. [{item['website']}] {item['instruction']}")

if __name__ == '__main__':
    main()
