# Knowledge Base: Model Training (`scripts/finetune_gemini.py`)

## 1. Purpose
This script orchestrates the **Supervised Fine-Tuning (SFT)** of the Gemini model on Google Cloud Vertex AI. It handles data preparation, upload to Cloud Storage, and job submission.

## 2. Key Configuration

### A. Model Selection
*   **Base Model**: `gemini-2.5-flash`
    *   *Reasoning*: Chosen for its balance of speed (low latency) and reasoning capability. It is significantly faster and cheaper than Pro models, making it ideal for agentic tasks requiring many steps.
*   **Job Name**: `mind2web-flow-generator-v2`

### B. Hyperparameters
*   **Epochs**: `5` (Hardcoded constant `EPOCHS`)
*   **Adapter Size**: `4` (LoRA rank)
*   **Learning Rate Multiplier**: `1.0`
*   **Location**: `us-east1`

## 3. Data Preparation Logic

### A. Format Conversion (`convert_to_jsonl`)
Vertex AI requires a specific JSONL format for chat models. The script converts our internal training data into this format:

**Input (Internal)**:
```json
{
  "user_summary": "Find bus stops...",
  "flows": [...]
}
```

**Output (Vertex AI)**:
```json
{
  "contents": [
    {
      "role": "user",
      "parts": [{
        "text": "Generate user interaction flows for an agent with this capability: The user wants to build an agent that can search for and retrieve restaurant availability on exploretock for pickup based on location, date, time, and guest count."
      }]
    },
    {
      "role": "model",
      "parts": [{
        "text": "[\n  \"Find restaurant availability for pickup at 'Aba - Austin' for 2 guests on October 26th at 7:00 PM.\",\n  \"Search for any available restaurant pickups in Chicago, IL, for 4 people on December 1st between 6:00 PM and 8:00 PM.\",\n  \"Check for pickup availability at 'The Alinea Group - Roister' for 1 person tomorrow, November 15th, at 6:30 PM.\"\n]"
      }]
    }
  ]
}
```

### B. Cloud Integration
1.  **Upload**: Uploads the prepared JSONL file to a Google Cloud Storage (GCS) bucket (`upload_to_gcs`).
2.  **Training**: Submits a `vertexai.tuning.sft.train` job pointing to that GCS URI.

## 4. Usage
```bash
python scripts/finetune_gemini.py \
  --project-id flowagent-479123 \
  --bucket-name data-bucket-flowagent
```

## 5. Dependencies
*   `google-cloud-aiplatform` (Vertex AI SDK)
*   `google-cloud-storage`
*   `python-dotenv` (For environment variables)

## 6. Critical Notes
*   **Authentication**: Requires `gcloud auth application-default login` to be run beforehand.
*   **Cost**: Fine-tuning incurs costs on Vertex AI. The script does *not* automatically stop the endpoint after training; this must be done manually or via a separate script.
