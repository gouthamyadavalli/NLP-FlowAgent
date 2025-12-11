#!/usr/bin/env python3
"""
Script to extract specific fields from Mind2Web train.jsonl file.
Extracts: website, domain, subdomain, and flow_description from each entry.
"""

import json
import os


def extract_fields_from_mind2web(input_file, output_file):
    """
    Extract website, domain, subdomain, and flow_description from train.jsonl.
    
    Args:
        input_file: Path to the input train.jsonl file
        output_file: Path to the output JSON file
    """
    extracted_data = []
    
    print(f"Reading from: {input_file}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            try:
                # Parse each line as JSON
                entry = json.loads(line.strip())
                
                # Extract the required fields
                extracted_entry = {
                    'website': entry.get('metadata', {}).get('website', ''),
                    'domain': entry.get('metadata', {}).get('domain', ''),
                    'subdomain': entry.get('metadata', {}).get('subdomain', ''),
                    'flow_description': entry.get('flow_description', '')
                }
                
                extracted_data.append(extracted_entry)
                
            except json.JSONDecodeError as e:
                print(f"Error parsing line {line_num}: {e}")
                continue
    
    # Write the extracted data to output file
    print(f"Writing {len(extracted_data)} entries to: {output_file}")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(extracted_data, f, indent=2, ensure_ascii=False)
    
    print(f"Successfully extracted {len(extracted_data)} entries!")
    print(f"Output saved to: {output_file}")


def main():
    # Define paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    
    input_file = os.path.join(project_root, 'data', 'mind2web', 'train.jsonl')
    output_file = os.path.join(project_root, 'data', 'mind2web', 'extracted_fields.json')
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        return
    
    # Extract fields
    extract_fields_from_mind2web(input_file, output_file)


if __name__ == '__main__':
    main()
