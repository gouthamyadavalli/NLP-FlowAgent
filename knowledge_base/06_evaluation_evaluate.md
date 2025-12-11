# Knowledge Base: Evaluation (`scripts/evaluate_model.py`)

## 1. Purpose
This script performs **comparative evaluation** between the Base Model (Gemini 2.5 Flash) and the Fine-Tuned Model. It measures how well the models generate plans compared to the ground truth.

## 2. Metrics

### A. Static Metrics
*   **ROUGE-L**: Measures the overlap of the longest common subsequence between the generated plan and the ground truth. Good for capturing structure.
*   **BLEU**: Measures n-gram overlap. Often low for code/JSON generation but provided for completeness.
*   **JSON Validity**: Checks if `json.loads()` succeeds on the output.
*   **Schema Compliance**: Checks if the parsed JSON is a list of strings/objects as expected.

### B. LLM-as-a-Judge
Since exact text matching (ROUGE/BLEU) is poor for evaluating semantic correctness (e.g., "Click 'Submit'" vs "Click 'Submit Button'" are semantically identical but textually different), we use an **LLM Judge**.

*   **Judge Model**: `Gemini 2.5 Flash` (Base model).
*   **Criteria (1-5 Scale)**:
    1.  **Adherence**: Does the plan follow the user's specific instructions?
    2.  **Realism**: Are the steps realistic for a web agent?
    3.  **Completeness**: Does the plan achieve the full goal?

## 3. Evaluation Logic (`evaluate_single_model`)
1.  Iterates through the test dataset.
2.  Generates a plan using the model under test.
3.  Calculates all metrics (Latency, Validity, ROUGE, BLEU, Judge Scores).
4.  Aggregates results into averages.

## 4. Output
Generates a markdown report (`comparative_report.md`) with a table comparing the Base and Tuned models:

| Metric | Base Model | Tuned Model | Delta |
|---|---|---|---|
| Avg Latency | ... | ... | ... |
| JSON Validity | ... | ... | ... |
| Judge: Adherence | ... | ... | ... |

## 5. Usage
```bash
python scripts/evaluate_model.py \
  --tuned-model projects/.../endpoints/... \
  --input-file data/mind2web/test_dataset.json \
  --output-file comparative_report.md
```
