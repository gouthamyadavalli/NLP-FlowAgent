#!/usr/bin/env python3
"""
Convert Mind2Web dataset to canonical format for fine-tuning.

This script:
1. Loads Mind2Web train/validation splits from HuggingFace
2. Converts to canonical action sequence format
3. Creates (goal + context) → [actions] pairs for fine-tuning
4. Saves in format ready for LLM training
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from datasets import load_dataset

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))


def simplify_html(html: str, max_length: int = 2000) -> str:
    """Simplify HTML to key elements for context"""
    try:
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove scripts, styles, comments
        for tag in soup(['script', 'style', 'meta', 'link', 'svg']):
            tag.decompose()
        
        # Get text content with structure
        text = soup.get_text(separator=' ', strip=True)
        
        # Truncate if too long
        if len(text) > max_length:
            text = text[:max_length] + '...'
        
        return text
    except:
        return html[:max_length] if html else ""


def convert_mind2web_action(action: Dict) -> Optional[Dict]:
    """Convert Mind2Web action to canonical format"""
    
    op_type = action.get('operation', {}).get('op', '')
    
    # Map Mind2Web operations to canonical types
    type_mapping = {
        'CLICK': 'click',
        'TYPE': 'input',
        'SELECT': 'select',
        'GOTO': 'navigate',
    }
    
    action_type = type_mapping.get(op_type)
    if not action_type:
        return None
    
    canonical_action = {'type': action_type}
    
    # Extract locator
    element = action.get('pos_candidates', [{}])[0] if action.get('pos_candidates') else {}
    
    locator = {}
    if 'text' in element and element['text']:
        locator['text'] = element['text'].strip()
    if 'attributes' in element:
        attrs = element['attributes']
        if 'data-testid' in attrs:
            locator['data-testid'] = attrs['data-testid']
        if 'role' in attrs:
            locator['role'] = attrs['role']
    
    if locator and action_type != 'navigate':
        canonical_action['locator'] = locator
    
    # Extract value
    if action_type == 'input' or action_type == 'select':
        value = action.get('operation', {}).get('value', '')
        if value:
            canonical_action['value'] = value
    elif action_type == 'navigate':
        url = action.get('operation', {}).get('url', '')
        if url:
            canonical_action['value'] = url
    
    return canonical_action


def convert_mind2web_example(example: Dict, index: int) -> Optional[Dict]:
    """Convert a Mind2Web example to canonical format"""
    
    try:
        # Extract goal
        goal = example.get('confirmed_task', '') or example.get('annotation_id', f'task_{index}')
        
        # Extract actions
        actions = []
        for action_data in example.get('actions', []):
            canonical_action = convert_mind2web_action(action_data)
            if canonical_action:
                actions.append(canonical_action)
        
        if not actions:
            return None
        
        # Get webpage context (simplified)
        html_context = ""
        if 'cleaned_html' in example:
            html_context = simplify_html(example['cleaned_html'])
        
        # Get website info
        website = example.get('website', 'unknown')
        domain = example.get('domain', 'unknown')
        
        return {
            'id': f'mind2web_{index}_{website}',
            'goal': goal,
            'website': website,
            'domain': domain,
            'html_context': html_context,
            'actions': actions,
            'metadata': {
                'source': 'mind2web',
                'original_index': index,
                'subdomain': example.get('subdomain', ''),
                'num_actions': len(actions)
            }
        }
    
    except Exception as e:
        print(f"Error converting example {index}: {e}")
        return None


def create_training_example(example: Dict) -> Dict:
    """Format example for instruction tuning"""
    
    # Create input context
    input_parts = [f"Goal: {example['goal']}"]
    
    if example['html_context']:
        input_parts.append(f"Webpage context: {example['html_context'][:500]}...")
    
    input_text = "\n\n".join(input_parts)
    
    # Create output (action sequence JSON)
    output = json.dumps(example['actions'], indent=2)
    
    return {
        'instruction': 'Generate the action sequence to accomplish this goal on the webpage.',
        'input': input_text,
        'output': output,
        'metadata': example['metadata']
    }


def main():
    print("Mind2Web Dataset Converter")
    print("=" * 50)
    
    # Load Mind2Web dataset
    print("\n1. Loading Mind2Web dataset from HuggingFace...")
    try:
        # Load validation split (smaller, for testing)
        dataset = load_dataset('osunlp/Mind2Web', 'raw', split='validation')
        print(f"   Loaded {len(dataset)} validation examples")
    except Exception as e:
        print(f"   Error loading dataset: {e}")
        print("   Trying with train split subset...")
        try:
            dataset = load_dataset('osunlp/Mind2Web', 'raw', split='train[:100]')
            print(f"   Loaded {len(dataset)} training examples (subset)")
        except Exception as e2:
            print(f"   Failed to load dataset: {e2}")
            return
    
    # Convert examples
    print("\n2. Converting to canonical format...")
    canonical_examples = []
    
    for i, example in enumerate(dataset):
        if i % 10 == 0:
            print(f"   Processing {i}/{len(dataset)}...")
        
        converted = convert_mind2web_example(example, i)
        if converted:
            canonical_examples.append(converted)
    
    print(f"   Converted {len(canonical_examples)} examples")
    
    if not canonical_examples:
        print("   No examples converted! Check Mind2Web format.")
        return
    
    # Create training examples
    print("\n3. Formatting for fine-tuning...")
    training_examples = []
    
    for example in canonical_examples:
        training_examples.append(create_training_example(example))
    
    print(f"   Created {len(training_examples)} training examples")
    
    # Save outputs
    output_dir = Path('data/processed/finetuning')
    output_dir.mkdir(exist_ok=True, parents=True)
    
    print("\n4. Saving datasets...")
    
    # Save canonical examples
    with open(output_dir / 'canonical_examples.json', 'w') as f:
        json.dump(canonical_examples, f, indent=2)
    print(f"   Saved: {output_dir / 'canonical_examples.json'}")
    
    # Save OpenAI format (JSONL)
    openai_examples = []
    for ex in training_examples:
        openai_examples.append({
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert at predicting UI action sequences. Given a goal and webpage context, you generate the precise sequence of actions (navigate, click, input, select, wait, assert) needed to accomplish the goal."
                },
                {
                    "role": "user",
                    "content": ex['input']
                },
                {
                    "role": "assistant",
                    "content": ex['output']
                }
            ]
        })
    
    with open(output_dir / 'openai_format.jsonl', 'w') as f:
        for example in openai_examples:
            f.write(json.dumps(example) + '\n')
    print(f"   Saved: {output_dir / 'openai_format.jsonl'}")
    
    # Save Alpaca format (JSON)
    alpaca_examples = []
    for ex in training_examples:
        alpaca_examples.append({
            'instruction': ex['instruction'],
            'input': ex['input'],
            'output': ex['output']
        })
    
    with open(output_dir / 'alpaca_format.json', 'w') as f:
        json.dump(alpaca_examples, f, indent=2)
    print(f"   Saved: {output_dir / 'alpaca_format.json'}")
    
    # Generate statistics
    print("\n5. Dataset Statistics:")
    print(f"   Total examples: {len(canonical_examples)}")
    
    # By domain
    domains = {}
    for ex in canonical_examples:
        domain = ex['domain']
        domains[domain] = domains.get(domain, 0) + 1
    
    print(f"\n   By domain:")
    for domain, count in sorted(domains.items(), key=lambda x: -x[1])[:10]:
        print(f"     {domain}: {count}")
    
    # Action stats
    total_actions = sum(ex['metadata']['num_actions'] for ex in canonical_examples)
    avg_actions = total_actions / len(canonical_examples)
    print(f"\n   Average actions per example: {avg_actions:.1f}")
    
    # Save stats
    stats = {
        'total_examples': len(canonical_examples),
        'total_actions': total_actions,
        'avg_actions_per_example': avg_actions,
        'domains': domains,
        'sample_examples': [
            {
                'id': ex['id'],
                'goal': ex['goal'],
                'num_actions': ex['metadata']['num_actions']
            }
            for ex in canonical_examples[:5]
        ]
    }
    
    with open(output_dir / 'stats.json', 'w') as f:
        json.dump(stats, f, indent=2)
    print(f"   Saved: {output_dir / 'stats.json'}")
    
    print("\n" + "=" * 50)
    print("✅ Dataset conversion complete!")
    print(f"\nOutputs in: {output_dir}/")
    print(f"  - canonical_examples.json ({len(canonical_examples)} examples)")
    print(f"  - openai_format.jsonl (for OpenAI fine-tuning)")
    print(f"  - alpaca_format.json (for Llama/open-source)")
    print(f"  - stats.json (dataset statistics)")


if __name__ == '__main__':
    main()
