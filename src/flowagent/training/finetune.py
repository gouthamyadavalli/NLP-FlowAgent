#!/usr/bin/env python3
"""
Script to fine-tune Gemini using Google Cloud Vertex AI.
This script prepares the data from `synthetic_flows.json`, converts it to JSONL,
and initiates a supervised fine-tuning (SFT) job on Vertex AI.

Prerequisites:
1. Google Cloud Project with Vertex AI API enabled.
2. Google Cloud Storage bucket for training data.
3. Authenticated environment (gcloud auth application-default login).

Usage:
    python scripts/finetune_gemini.py --project-id YOUR_PROJECT_ID --bucket-name YOUR_BUCKET_NAME
"""

import json
import os
import time
import logging
import argparse
from typing import List, Dict, Any
from dotenv import load_dotenv

# Vertex AI imports
import vertexai
from vertexai.tuning import sft

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
# 'gemini-2.5-flash' is the correct ID found in Model Garden.
BASE_MODEL = 'gemini-2.5-flash'
LOCATION = 'us-east1'
EPOCHS = 5

def load_dataset(file_path: str) -> List[Dict[str, Any]]:
    """Load the dataset from the JSON file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dataset file not found: {file_path}")
    
    logger.info(f"Loading dataset from {file_path}...")
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    logger.info(f"Loaded {len(data)} entries.")
    return data

def convert_to_jsonl(data: List[Dict[str, Any]], output_path: str):
    """
    Convert dataset to JSONL format required by Vertex AI for Gemini.
    Format: {"contents": [{"role": "user", "parts": [{"text": "..."}]}, {"role": "model", "parts": [{"text": "..."}]}]}
    """
    logger.info(f"Converting data to JSONL format at {output_path}...")
    
    with open(output_path, 'w', encoding='utf-8') as f:
        count = 0
        for entry in data:
            user_summary = entry.get('user_summary', '')
            flows = entry.get('flows', [])
            flows_str = json.dumps(flows, indent=2)
            
            if user_summary and flows:
                example = {
                    "contents": [
                        {
                            "role": "user",
                            "parts": [{"text": f"Generate user interaction flows for an agent with this capability: {user_summary}"}]
                        },
                        {
                            "role": "model",
                            "parts": [{"text": flows_str}]
                        }
                    ]
                }
                f.write(json.dumps(example) + '\n')
                count += 1
                
    logger.info(f"Wrote {count} examples to {output_path}")

def upload_to_gcs(local_path: str, bucket_name: str, destination_blob_name: str) -> str:
    """Uploads a file to the bucket."""
    try:
        from google.cloud import storage
    except ImportError:
        logger.error("google-cloud-storage library not found. Please install it: pip install google-cloud-storage")
        raise

    logger.info(f"Uploading {local_path} to gs://{bucket_name}/{destination_blob_name}...")
    
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(destination_blob_name)

    blob.upload_from_filename(local_path)

    uri = f"gs://{bucket_name}/{destination_blob_name}"
    logger.info(f"File uploaded to {uri}")
    return uri

def create_tuning_job(project_id: str, gcs_uri: str):
    """Create and launch the fine-tuning job on Vertex AI."""
    
    logger.info(f"Initializing Vertex AI (Project: {project_id}, Location: {LOCATION})...")
    vertexai.init(project=project_id, location=LOCATION)
    
    logger.info(f"Starting SFT job for base model: {BASE_MODEL}")
    
    try:
        sft_tuning_job = sft.train(
            source_model=BASE_MODEL,
            train_dataset=gcs_uri,
            epochs=EPOCHS,
            adapter_size=4, # Default adapter size
            learning_rate_multiplier=1.0,
            tuned_model_display_name="mind2web-flow-generator-v2"
        )
        
        logger.info("Tuning job submitted successfully.")
        logger.info(f"Job State: {sft_tuning_job.state}")
        
        # Optional: Poll for completion
        # while not sft_tuning_job.has_ended:
        #     time.sleep(60)
        #     sft_tuning_job.refresh()
        #     logger.info(f"Job Status: {sft_tuning_job.state}")
            
        logger.info(f"Tuned Model Name: {sft_tuning_job.tuned_model_name}")
        logger.info(f"Endpoint Name: {sft_tuning_job.tuned_model_endpoint_name}")
        
        return sft_tuning_job
        
    except Exception as e:
        logger.error(f"Failed to create tuning job: {e}")
        raise

def main():
    parser = argparse.ArgumentParser(description='Fine-tune Gemini on Vertex AI')
    parser.add_argument('--project-id', type=str, help='Google Cloud Project ID')
    parser.add_argument('--bucket-name', type=str, help='GCS Bucket Name for training data')
    args = parser.parse_args()

    # Load environment variables as fallback
    load_dotenv()
    project_id = args.project_id or os.getenv('GOOGLE_CLOUD_PROJECT') or 'flowagent-479123'
    bucket_name = args.bucket_name or os.getenv('GCS_BUCKET_NAME') or 'data-bucket-flowagent'
    
    # Define paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    input_file = os.path.join(project_root, 'data', 'processed', 'training', 'synthetic_flows.json')
    jsonl_file = os.path.join(project_root, 'data', 'processed', 'training', 'training_data.jsonl')
    
    # 1. Load Data
    try:
        data = load_dataset(input_file)
    except Exception as e:
        logger.error(e)
        return

    # 2. Convert to JSONL
    convert_to_jsonl(data, jsonl_file)
    
    if not project_id or not bucket_name:
        logger.warning("\nIMPORTANT: To run the fine-tuning job, you must provide a Project ID and GCS Bucket Name.")
        logger.warning(f"Training data has been prepared at: {jsonl_file}")
        logger.warning("Usage: python scripts/finetune_gemini.py --project-id YOUR_PROJECT_ID --bucket-name YOUR_BUCKET_NAME")
        return

    # 3. Upload to GCS
    try:
        gcs_uri = upload_to_gcs(jsonl_file, bucket_name, 'training_data.jsonl')
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return

    # 4. Launch Tuning Job
    create_tuning_job(project_id, gcs_uri)

if __name__ == '__main__':
    main()
