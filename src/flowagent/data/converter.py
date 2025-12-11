#!/usr/bin/env python3
"""
Mind2Web → Canonical Action Schema Converter

Converts Mind2Web dataset to FlowAgent's canonical action format:
- Action types: navigate, click, input, select, wait, assert, submit, scroll
- Stable locators: data-testid, xpath, css, text
- Outputs JSONL with {id, flow_description, actions, metadata}

Usage:
    python src/flowagent/data/converter.py --input data/raw/mind2web.json --output data/processed/canonical/canonical.jsonl
    python src/flowagent/data/converter.py --input data/raw/mind2web.json --output data/processed/canonical/canonical.jsonl --limit 100
"""

import json
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class CanonicalAction:
    """Canonical action schema for FlowAgent"""
    type: str  # navigate, click, input, select, wait, assert, submit, scroll
    locator: Optional[Dict[str, str]] = None  # {data-testid?, xpath?, css?, text?}
    value: Optional[str] = None  # for input/select
    meta: Optional[Dict[str, Any]] = None  # additional context (screenshot, timestamp, etc.)


@dataclass
class CanonicalFlow:
    """Canonical flow representation"""
    id: str
    flow_description: str
    actions: List[Dict[str, Any]]
    metadata: Dict[str, Any]


class Mind2WebConverter:
    """Converts Mind2Web format to canonical FlowAgent schema"""
    
    # Mapping from Mind2Web action types to canonical types
    ACTION_TYPE_MAPPING = {
        'CLICK': 'click',
        'TYPE': 'input',
        'SELECT': 'select',
        'GOTO': 'navigate',
        'SCROLL': 'scroll',
        'WAIT': 'wait',
        'SUBMIT': 'submit',
        'ASSERT': 'assert',
        # Add more mappings as needed based on actual Mind2Web schema
    }
    
    def __init__(self):
        self.stats = {
            'total_flows': 0,
            'total_actions': 0,
            'action_type_counts': {},
            'skipped_flows': 0,
            'conversion_errors': []
        }
    
    def convert_locator(self, m2w_candidate: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """
        Convert Mind2Web candidate element to canonical locator.
        
        Args:
            m2w_candidate: Dict with 'attributes' (str), 'tag', etc.
        """
        if not m2w_candidate:
            return None
        
        locator = {}
        
        # Parse attributes JSON string
        attrs = {}
        if 'attributes' in m2w_candidate and isinstance(m2w_candidate['attributes'], str):
            try:
                attrs = json.loads(m2w_candidate['attributes'])
            except:
                pass
        elif 'attributes' in m2w_candidate and isinstance(m2w_candidate['attributes'], dict):
            attrs = m2w_candidate['attributes']
            
        # 1. Try data-testid
        if 'data-testid' in attrs:
            locator['data-testid'] = attrs['data-testid']
        elif 'data-test-id' in attrs:
            locator['data-testid'] = attrs['data-test-id']
            
        # 2. Try ID
        if 'id' in attrs:
            locator['css'] = f"#{attrs['id']}"
            
        # 3. Try Name (common for inputs)
        elif 'name' in attrs:
            locator['css'] = f"[name='{attrs['name']}']"
            
        # 4. Try Class (fallback, often brittle)
        elif 'class' in attrs:
            # Use first class as simple selector
            classes = attrs['class'].split()
            if classes:
                locator['css'] = f".{classes[0]}"
        
        # 5. Text (if available in candidate or attributes)
        text = m2w_candidate.get('text') or attrs.get('text') or attrs.get('aria-label')
        if text:
            locator['text'] = str(text).strip()[:100]
            
        # 6. Tag fallback
        if not locator and 'tag' in m2w_candidate:
            locator['css'] = m2w_candidate['tag']
            
        return locator if locator else None
    
    def convert_action(self, m2w_action: Dict[str, Any]) -> Optional[CanonicalAction]:
        """Convert a single Mind2Web action to canonical format"""
        try:
            # Extract action type and value from operation
            operation = m2w_action.get('operation', {})
            if isinstance(operation, dict):
                op_type = operation.get('op', '').upper()
                value = operation.get('value', '')
            else:
                # Fallback if operation is string (unlikely based on inspection)
                op_type = str(operation).upper()
                value = ''
            
            action_type = self.ACTION_TYPE_MAPPING.get(op_type, None)
            
            if not action_type:
                # Try to infer
                if 'CLICK' in op_type:
                    action_type = 'click'
                elif 'TYPE' in op_type or 'SELECT' in op_type:
                    action_type = 'input' if 'TYPE' in op_type else 'select'
                else:
                    return None
            
            # Update stats
            self.stats['action_type_counts'][action_type] = \
                self.stats['action_type_counts'].get(action_type, 0) + 1
            
            # Extract locator from pos_candidates
            # Mind2Web provides multiple candidates, first one is usually the target
            candidates = m2w_action.get('pos_candidates', [])
            target = candidates[0] if candidates else None
            
            locator = self.convert_locator(target)
            
            # Ensure value is string
            if value and not isinstance(value, str):
                value = str(value)
            
            # Metadata
            meta = {
                'original_op': op_type,
                'action_uid': m2w_action.get('action_uid'),
            }
            
            return CanonicalAction(
                type=action_type,
                locator=locator,
                value=value,
                meta=meta
            )
            
        except Exception as e:
            self.stats['conversion_errors'].append(str(e))
            return None
    
    def convert_flow(self, m2w_flow: Dict[str, Any]) -> Optional[CanonicalFlow]:
        """Convert a Mind2Web flow/task to canonical format"""
        try:
            # Extract flow ID and description
            flow_id = m2w_flow.get('annotation_id') or m2w_flow.get('task_id') or f"flow_{self.stats['total_flows']}"
            description = m2w_flow.get('confirmed_task') or m2w_flow.get('task_description') or m2w_flow.get('intent', '')
            
            # Convert actions
            m2w_actions = m2w_flow.get('actions') or m2w_flow.get('steps', [])
            canonical_actions = []
            
            for m2w_action in m2w_actions:
                canonical_action = self.convert_action(m2w_action)
                if canonical_action:
                    canonical_actions.append(asdict(canonical_action))
                    self.stats['total_actions'] += 1
            
            # Skip flows with no valid actions
            if not canonical_actions:
                self.stats['skipped_flows'] += 1
                return None
            
            # Metadata
            metadata = {
                'domain': m2w_flow.get('domain'),
                'website': m2w_flow.get('website'),
                'subdomain': m2w_flow.get('subdomain'),
                'split': m2w_flow.get('split'),
                'original_id': flow_id,
            }
            metadata = {k: v for k, v in metadata.items() if v is not None}
            
            # Add initial navigation action
            website = m2w_flow.get('website', '').lower()
            url = None
            if website == 'exploretock':
                url = "https://www.exploretock.com"
            elif website == 'enterprise':
                url = "https://www.enterprise.com"
            elif website:
                url = f"https://www.{website}.com"
            
            if url:
                nav_action = {
                    "type": "navigate",
                    "value": url,
                    "locator": None,
                    "meta": {"inferred_url": True}
                }
                canonical_actions.insert(0, nav_action)
                self.stats['total_actions'] += 1
                self.stats['action_type_counts']['navigate'] = \
                    self.stats['action_type_counts'].get('navigate', 0) + 1
            
            self.stats['total_flows'] += 1
            
            return CanonicalFlow(
                id=flow_id,
                flow_description=description,
                actions=canonical_actions,
                metadata=metadata
            )
            
        except Exception as e:
            self.stats['conversion_errors'].append(f"Flow conversion error: {str(e)}")
            self.stats['skipped_flows'] += 1
            return None
    
    def convert_dataset(self, input_source: Any, output_path: Path, limit: Optional[int] = None, is_hf_dataset: bool = False):
        """Convert entire Mind2Web dataset"""
        
        if is_hf_dataset:
            print(f"📂 Loading Mind2Web data from Hugging Face: {input_source}")
            # input_source is the dataset object
            data = input_source
            total_count = len(data)
            print(f"📊 Found {total_count} flows in dataset")
        else:
            print(f"📂 Reading Mind2Web data from: {input_source}")
            input_path = Path(input_source)
            # Read input (could be JSON or JSONL)
            with input_path.open('r', encoding='utf-8') as f:
                first_char = f.read(1)
                f.seek(0)
                
                if first_char == '[':
                    # JSON array
                    data = json.load(f)
                else:
                    # JSONL
                    data = [json.loads(line) for line in f if line.strip()]
            print(f"📊 Found {len(data)} flows in input")
        
        if limit:
            if is_hf_dataset:
                # For HF dataset, we can slice or take
                data = data.select(range(limit))
            else:
                data = data[:limit]
            print(f"⚠️  Limited to first {limit} flows")
        
        # Convert and write
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with output_path.open('w', encoding='utf-8') as out_f:
            for m2w_flow in data:
                canonical_flow = self.convert_flow(m2w_flow)
                if canonical_flow:
                    out_f.write(json.dumps(asdict(canonical_flow), ensure_ascii=False) + '\n')
        
        print(f"\n✅ Conversion complete!")
        print(f"   Output: {output_path}")
        print(f"   Total flows: {self.stats['total_flows']}")
        print(f"   Total actions: {self.stats['total_actions']}")
        print(f"   Skipped flows: {self.stats['skipped_flows']}")
        print(f"\n📈 Action type distribution:")
        for action_type, count in sorted(self.stats['action_type_counts'].items(), key=lambda x: -x[1]):
            print(f"   {action_type:12s}: {count:5d}")
        
        if self.stats['conversion_errors']:
            print(f"\n⚠️  {len(self.stats['conversion_errors'])} conversion errors (showing first 5):")
            for err in self.stats['conversion_errors'][:5]:
                print(f"   - {err}")


def main():
    parser = argparse.ArgumentParser(description='Convert Mind2Web to canonical FlowAgent format')
    parser.add_argument('--input', '-i', help='Path to Mind2Web JSON/JSONL file')
    parser.add_argument('--dataset', '-d', help='Hugging Face dataset name (e.g. osunlp/Mind2Web)')
    parser.add_argument('--split', '-s', default='train', help='Dataset split to use (default: train)')
    parser.add_argument('--output', '-o', required=True, help='Output path for canonical JSONL')
    parser.add_argument('--limit', '-l', type=int, help='Limit number of flows to convert (for testing)')
    
    args = parser.parse_args()
    
    converter = Mind2WebConverter()
    output_path = Path(args.output)
    
    if args.dataset:
        from datasets import load_dataset
        print(f"🚀 Loading dataset {args.dataset} split {args.split}...")
        ds = load_dataset(args.dataset, split=args.split)
        converter.convert_dataset(ds, output_path, limit=args.limit, is_hf_dataset=True)
    elif args.input:
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"❌ Input file not found: {input_path}")
            return
        converter.convert_dataset(input_path, output_path, limit=args.limit, is_hf_dataset=False)
    else:
        print("❌ Error: Must provide either --input or --dataset")
        return
    
    return 0


if __name__ == '__main__':
    main()
