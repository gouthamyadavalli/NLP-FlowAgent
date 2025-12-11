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
import os
import sys
from pathlib import Path
from typing import List, Dict, Optional
from dotenv import load_dotenv
from datasets import load_dataset
from bs4 import BeautifulSoup

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment variables
load_dotenv()


def simplify_html(html: str, max_length: int = 2000) -> str:
    """Simplify HTML to key elements for context"""
    try:
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove scripts, styles, comments
        for tag in soup(['script', 'style', 'meta', 'link']):
            tag.decompose()
        
        # Get text content with structure
        text = soup.get_text(separator=' ', strip=True)
        
        # Truncate if too long
        if len(text) > max_length:
            text = text[:max_length] + '...'
        
        return text
    except:
        return html[:max_length]


def load_existing_flows() -> List[Dict]:
    """Load existing flows as examples"""
    flows = []
    
    # Load auth site flows
    auth_dir = Path('data/lovable/auth_site')
    for file in auth_dir.glob('*.json'):
        if file.name != 'flows.json':
            with open(file) as f:
                flows.append(json.load(f))
    
    # Load Mind2Web canonical flows
    mind2web_dir = Path('data/processed/canonical')
    for file in mind2web_dir.glob('*.json'):
        with open(file) as f:
            flows.append(json.load(f))
    
    return flows


def create_few_shot_examples(flows: List[Dict]) -> str:
    """Create few-shot examples for Gemini"""
    examples = []
    
    # Use first 3 flows as examples
    for flow in flows[:3]:
        flow_json = {
            "id": flow['id'],
            "flow_description": flow['flow_description'],
            "actions": flow['actions']
        }
        
        examples.append(f"""
Description: {flow['flow_description']}

Flow JSON:
{json.dumps(flow_json, indent=2)}
""")
    
    return "\n---\n".join(examples)


async def generate_paraphrases(flow: Dict, num_variations: int = 5) -> List[str]:
    """Generate paraphrased descriptions for a flow"""
    
    prompt = f"""Given this UI flow description, generate {num_variations} different ways to describe the same task.
Make them natural and varied (different sentence structures, detail levels, perspectives).

Original: {flow['flow_description']}

Generate {num_variations} paraphrases, one per line:"""

    try:
        response = model.invoke(prompt)
        
        # Parse line-by-line
        paraphrases = [
            line.strip() 
            for line in response.content.strip().split('\n') 
            if line.strip() and not line.strip().startswith('#')
        ]
        
        return paraphrases[:num_variations]
    
    except Exception as e:
        print(f"Error generating paraphrases: {e}")
        return []


async def generate_new_flow(description: str, few_shot_examples: str) -> Dict:
    """Generate a new flow JSON from a description using Gemini"""
    
    prompt = f"""You are an expert at generating UI automation flows. Given a feature description, generate a precise JSON flow.

# Schema

A flow has:
- "id": string (snake_case identifier)
- "flow_description": string (the task description)
- "actions": array of action objects

Action types:
- navigate: {{"type": "navigate", "value": "URL"}}
- input: {{"type": "input", "locator": {{...}}, "value": "text"}}
- click: {{"type": "click", "locator": {{...}}}}
- select: {{"type": "select", "locator": {{...}}, "value": "option"}}
- wait: {{"type": "wait", "value": "milliseconds"}}
- assert: {{"type": "assert", "locator": {{...}}}}

Locators can use:
- "text": visible text on element
- "role": ARIA role (button, textbox, etc.)
- "data-testid": test identifier
- "css": CSS selector

# Examples

{few_shot_examples}

---

# Task

Generate a complete flow JSON for this description:

Description: {description}

Return ONLY valid JSON, no explanation:"""

    try:
        response = model.invoke(prompt)
        
        # Extract JSON from response
        text = response.content.strip()
        
        # Remove markdown code blocks if present
        if text.startswith('```'):
            text = text.split('```')[1]
            if text.startswith('json'):
                text = text[4:]
            text = text.strip()
        
        flow = json.loads(text)
        return flow
    
    except Exception as e:
        print(f"Error generating flow: {e}")
        return None


async def generate_new_scenarios(num_scenarios: int = 20) -> List[str]:
    """Generate completely new UI automation scenarios"""
    
    prompt = f"""Generate {num_scenarios} diverse UI automation scenarios that a developer might need to test.

Include variety across:
- Domains: e-commerce, social media, admin panels, blogs, dashboards, forms
- Complexity: simple (2-3 steps) to complex (8-10 steps)
- Action types: navigation, forms, searches, filters, uploads, downloads

Format: One scenario per line, as a clear task description.

Example scenarios:
- User adds item to shopping cart and proceeds to checkout
- Admin user creates a new blog post with title and content
- User filters product list by price range and category

Generate {num_scenarios} NEW scenarios:"""

    try:
        response = model.invoke(prompt)
        
        scenarios = [
            line.strip() 
            for line in response.content.strip().split('\n') 
            if line.strip() and not line.strip().startswith('#')
        ]
        
        # Clean up numbering if present
        scenarios = [
            s.split('. ', 1)[-1] if s.split('.', 1)[0].isdigit() else s
            for s in scenarios
        ]
        
        return scenarios[:num_scenarios]
    
    except Exception as e:
        print(f"Error generating scenarios: {e}")
        return []


async def main():
    print("FlowAgent Dataset Generator (Gemini)")
    print("=" * 50)
    
    # Load existing flows
    print("\n1. Loading existing flows...")
    existing_flows = load_existing_flows()
    print(f"   Loaded {len(existing_flows)} flows")
    
    # Create few-shot examples
    few_shot_examples = create_few_shot_examples(existing_flows)
    
    all_training_examples = []
    
    # Step 1: Base examples from existing flows
    print("\n2. Creating base examples from existing flows...")
    for flow in existing_flows:
        flow_clean = {
            "id": flow['id'],
            "flow_description": flow['flow_description'],
            "actions": flow['actions']
        }
        
        all_training_examples.append({
            "input": flow['flow_description'],
            "output": json.dumps(flow_clean, indent=2),
            "metadata": {
                "source": "existing",
                "variation": "base"
            }
        })
    
    print(f"   Created {len(all_training_examples)} base examples")
    
    # Step 2: Generate paraphrases for existing flows
    print("\n3. Generating paraphrased variations...")
    paraphrase_count = 0
    
    for flow in existing_flows:
        print(f"   Paraphrasing: {flow['flow_description'][:50]}...")
        paraphrases = await generate_paraphrases(flow, num_variations=5)
        
        for i, paraphrase in enumerate(paraphrases):
            flow_clean = {
                "id": flow['id'],
                "flow_description": paraphrase,
                "actions": flow['actions']
            }
            
            all_training_examples.append({
                "input": paraphrase,
                "output": json.dumps(flow_clean, indent=2),
                "metadata": {
                    "source": "paraphrase",
                    "variation": f"paraphrase_{i+1}",
                    "original_id": flow['id']
                }
            })
            paraphrase_count += 1
    
    print(f"   Created {paraphrase_count} paraphrased examples")
    
    # Step 3: Generate completely new scenarios
    print("\n4. Generating new scenarios...")
    new_scenarios = await generate_new_scenarios(num_scenarios=30)
    print(f"   Generated {len(new_scenarios)} new scenarios")
    
    # Step 4: Generate flows for new scenarios
    print("\n5. Generating flows for new scenarios...")
    new_flow_count = 0
    
    for i, scenario in enumerate(new_scenarios):
        print(f"   Generating flow {i+1}/{len(new_scenarios)}: {scenario[:50]}...")
        
        flow = await generate_new_flow(scenario, few_shot_examples)
        
        if flow and 'actions' in flow:
            all_training_examples.append({
                "input": scenario,
                "output": json.dumps(flow, indent=2),
                "metadata": {
                    "source": "generated",
                    "variation": "synthetic"
                }
            })
            new_flow_count += 1
        else:
            print(f"     ⚠️  Failed to generate valid flow")
        
        # Small delay to avoid rate limits
        await asyncio.sleep(0.5)
    
    print(f"   Created {new_flow_count} generated flows")
    
    # Summary
    print("\n" + "=" * 50)
    print("Dataset Generation Complete!")
    print(f"Total examples: {len(all_training_examples)}")
    print(f"  - Base: {len([e for e in all_training_examples if e['metadata']['source'] == 'existing'])}")
    print(f"  - Paraphrased: {len([e for e in all_training_examples if e['metadata']['source'] == 'paraphrase'])}")
    print(f"  - Generated: {len([e for e in all_training_examples if e['metadata']['source'] == 'generated'])}")
    
    # Save dataset
    output_dir = Path('data/finetuning')
    output_dir.mkdir(exist_ok=True)
    
    # Save raw examples
    with open(output_dir / 'raw_examples.json', 'w') as f:
        json.dump(all_training_examples, f, indent=2)
    
    # Save OpenAI format
    openai_examples = []
    for ex in all_training_examples:
        openai_examples.append({
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert at generating UI automation flows. Given a feature description, you generate precise JSON flows with actions like navigate, input, click, select, wait, and assert. Always use appropriate locators (text, role, data-testid, css) and include all necessary steps."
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
    
    # Save Alpaca format
    alpaca_examples = []
    for ex in all_training_examples:
        alpaca_examples.append({
            "instruction": "Generate a UI automation flow in JSON format for the following feature description.",
            "input": ex['input'],
            "output": ex['output']
        })
    
    with open(output_dir / 'alpaca_format.json', 'w') as f:
        json.dump(alpaca_examples, f, indent=2)
    
    print(f"\nSaved datasets to {output_dir}/")
    print(f"  - raw_examples.json")
    print(f"  - openai_format.jsonl ({len(openai_examples)} examples)")
    print(f"  - alpaca_format.json ({len(alpaca_examples)} examples)")
    
    # Create stats
    stats = {
        "total_examples": len(all_training_examples),
        "by_source": {},
        "sample_inputs": [ex['input'] for ex in all_training_examples[:10]]
    }
    
    for ex in all_training_examples:
        source = ex['metadata']['source']
        stats['by_source'][source] = stats['by_source'].get(source, 0) + 1
    
    with open(output_dir / 'stats.json', 'w') as f:
        json.dump(stats, f, indent=2)
    
    print(f"\nDataset ready for fine-tuning! 🎉")


if __name__ == '__main__':
    asyncio.run(main())
