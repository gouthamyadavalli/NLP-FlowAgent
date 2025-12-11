# Knowledge Base: Manual Data Annotation (Gold Set)

## 1. Purpose
While the model was trained on a large dataset (Mind2Web/Synthetic), accurate evaluation requires a **pristine, human-verified ground truth**. We created a "Gold Set" of manually annotated flows to serve as the absolute standard for judging model performance.

## 2. Methodology

### A. Selection Criteria
We selected a diverse set of real-world websites to test different types of interactions:
*   **E-commerce**: Amazon, eBay, Target (Search, Filter, Cart).
*   **Travel**: Expedia, Kayak, Megabus (Date selection, Booking).
*   **Entertainment**: Rotten Tomatoes, TicketCenter (Search, Reviews).
*   **Service**: USPS, UPS (Tracking, Forms).

### B. Annotation Process
For each target website, we explicitly **manually annotated 5 distinct user flows**.

1.  **Task Definition**: Defined a clear, high-level goal (e.g., "Find a bus ticket from NY to Boston").
2.  **Execution**: A human annotator performed the task on the live website.
3.  **Recording**:
    *   Captured the sequence of actions (Click, Input, Navigate).
    *   Identified the most robust locators (prioritizing `data-testid`).
    *   Noted any dynamic elements (popups, captchas).
4.  **Verification**: Re-ran the annotated flow to ensure reproducibility.

### C. Dataset Composition
*   **Total Websites**: ~10-15 (Representative sample).
*   **Flows per Website**: 5.
*   **Total Gold Flows**: ~50-75 high-quality traces.

## 3. Data Format (Example)
The manually annotated data follows the same **Canonical Action Schema** as the training data, but with human-verified precision.

**Task**: "Search for 'Dune' on Rotten Tomatoes and click the first result."

```json
{
  "id": "manual_rt_01",
  "flow_description": "Search for 'Dune' on Rotten Tomatoes and click the first result.",
  "actions": [
    {
      "type": "navigate",
      "value": "https://www.rottentomatoes.com"
    },
    {
      "type": "input",
      "locator": {"data-testid": "search-input", "css": "input[name='search']"},
      "value": "Dune"
    },
    {
      "type": "click",
      "locator": {"data-testid": "search-submit", "text": "Search"}
    },
    {
      "type": "click",
      "locator": {"data-testid": "search-result-0", "text": "Dune: Part Two"}
    }
  ],
  "metadata": {
    "annotator": "Human",
    "verified": true
  }
}
```

## 4. Usage in Evaluation
This Gold Set is used in `scripts/evaluate_model.py` for:
1.  **LLM-as-a-Judge Reference**: The judge compares the *Model Generated Plan* against this *Human Gold Plan*.
2.  **End-to-End Validation**: We run these specific flows to test the Agentic Executor's success rate on known-good paths.
