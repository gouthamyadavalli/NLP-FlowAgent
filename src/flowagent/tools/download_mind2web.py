#!/usr/bin/env python3
"""
Mind2Web Dataset Downloader

Downloads the Mind2Web dataset from the official repository.
The dataset contains web navigation tasks with HTML snapshots and action sequences.

Usage:
    python scripts/download_mind2web.py
    python scripts/download_mind2web.py --output-dir data/raw
"""

import argparse
import json
import requests
from pathlib import Path
from typing import Optional
from tqdm import tqdm


class Mind2WebDownloader:
    """Downloads Mind2Web dataset from official sources"""
    
    # Official Mind2Web dataset URLs (raw GitHub)
    BASE_URL = "https://raw.githubusercontent.com/OSU-NLP-Group/Mind2Web/main/data"
    
    FILES = {
        'train': 'train/train_*.json',  # Multiple files
        'dev': 'test/test_task.json',
        'test_task': 'test/test_task.json',
        'test_website': 'test/test_website.json',
        'test_domain': 'test/test_domain.json',
    }
    
    # Alternative: Use HuggingFace datasets library
    HF_DATASET = "osunlp/Mind2Web"
    
    def __init__(self, output_dir: str = "data/raw"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def download_file(self, url: str, output_path: Path) -> bool:
        """Download a file with progress bar"""
        try:
            print(f"📥 Downloading: {output_path.name}")
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            with output_path.open('wb') as f, tqdm(
                total=total_size,
                unit='iB',
                unit_scale=True,
                unit_divisor=1024,
            ) as pbar:
                for chunk in response.iter_content(chunk_size=8192):
                    size = f.write(chunk)
                    pbar.update(size)
            
            print(f"✅ Downloaded: {output_path}")
            return True
        
        except Exception as e:
            print(f"❌ Error downloading {url}: {e}")
            return False
    
    def verify_file(self, file_path: Path) -> bool:
        """Verify downloaded file is valid JSON"""
        try:
            with file_path.open('r') as f:
                data = json.load(f)
                print(f"   ✓ Valid JSON with {len(data)} records")
                return True
        except Exception as e:
            print(f"   ✗ Invalid JSON: {e}")
            return False
    
    def download_via_hf(self, splits: Optional[list] = None, limit: Optional[int] = None):
        """Download using Hugging Face datasets library"""
        from datasets import load_dataset
        
        if splits is None:
            splits = ['train']
            
        print(f"🚀 Downloading via Hugging Face: {self.HF_DATASET}")
        print(f"📁 Output directory: {self.output_dir}")
        if limit:
            print(f"⚠️  Limiting to {limit} examples per split")
        
        results = {}
        
        for split in splits:
            # Map 'dev' to 'test_task'
            hf_split = 'test_task' if split == 'dev' else split
            
            # Fallback: if dev/test requested but not available, warn and skip (or user can use train)
            if hf_split not in ['train']:
                print(f"⚠️  Split '{split}' (mapped to '{hf_split}') not found in public HF dataset.")
                print(f"   Available splits: ['train']")
                if split == 'dev':
                    print("   💡 Tip: Use 'train' with --limit to create a proxy dev set.")
                continue
                
            output_path = self.output_dir / f"mind2web_{split}.json"
            if output_path.exists():
                print(f"⏭️  Skipping {split} (already exists)")
                results[split] = 'exists'
                continue

            print(f"📥 Loading split: {hf_split} (streaming)")
            try:
                # Use streaming to avoid downloading huge files if we just want a subset
                dataset = load_dataset(self.HF_DATASET, split=hf_split, streaming=True)
                
                if limit:
                    dataset = dataset.take(limit)
                
                print(f"💾 Saving to: {output_path}")
                
                data = [item for item in dataset]
                
                with output_path.open('w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                    
                print(f"✅ Saved {len(data)} records")
                results[split] = 'success'
                
            except Exception as e:
                print(f"❌ Error loading {hf_split}: {e}")
                results[split] = 'failed'
            
            print()
        
        # Print summary
        print("=" * 80)
        print("📊 Download Summary")
        print("=" * 80)
        for split, status in results.items():
            emoji = "✅" if status in ['success', 'exists'] else "❌"
            print(f"{emoji} {split:15s}: {status}")

    def download_all(self, splits: Optional[list] = None, limit: Optional[int] = None):
        """Download all or specific splits"""
        self.download_via_hf(splits, limit)

def main():
    parser = argparse.ArgumentParser(description='Download Mind2Web dataset')
    parser.add_argument(
        '--output-dir', '-o',
        default='data/raw',
        help='Output directory for downloaded files'
    )
    parser.add_argument(
        '--splits', '-s',
        nargs='+',
        choices=['train', 'dev', 'test_task', 'test_website', 'test_domain'],
        help='Specific splits to download (default: all)'
    )
    parser.add_argument(
        '--limit', '-l',
        type=int,
        help='Limit number of examples to download (useful for testing)'
    )
    
    args = parser.parse_args()
    
    downloader = Mind2WebDownloader(output_dir=args.output_dir)
    downloader.download_all(splits=args.splits, limit=args.limit)
    
    return 0


if __name__ == '__main__':
    exit(main())
