# Knowledge Base: Data Pipeline (`scripts/mind2web_converter.py`)

## 1. Purpose
This script is the entry point for the data pipeline. Its primary function is to **convert raw Mind2Web dataset entries into the FlowAgent Canonical Action Schema**. This standardization is crucial for training the model to output consistent, executable actions regardless of the underlying website.

## 2. Key Logic & Algorithms

### A. Canonical Action Schema
The script maps diverse web interactions into a unified set of 8 action types:
*   `navigate`: Go to a URL (inferred from website metadata).
*   `click`: Click an element.
*   `input`: Type text into a field.
*   `select`: Choose an option from a dropdown.
*   `wait`: Pause execution (inferred).
*   `assert`: Verify page state (inferred).
*   `submit`: Submit a form.
*   `scroll`: Scroll the page.

### B. Locator Heuristics (`convert_locator`)
One of the most critical functions is `convert_locator`. It attempts to find the most robust way to identify an element, prioritizing stability:

1.  **`data-testid`**: The gold standard for automation. If present, it is always preferred.
2.  **`id`**: Standard HTML ID.
3.  **`name`**: Common for input fields.
4.  **`class`**: Used as a fallback, though often brittle.
5.  **`text` / `aria-label`**: Semantic text, useful for buttons (e.g., "Submit").
6.  **Tag Name**: Last resort (e.g., just `button`).

### C. Action Mapping (`convert_action`)
The script translates Mind2Web's `operation` field:
*   `CLICK` -> `click`
*   `TYPE` -> `input`
*   `SELECT` -> `select`
*   `GOTO` -> `navigate`
*   ...and so on.

It also handles **candidate selection**. Mind2Web provides multiple "candidate" elements for an action; this script blindly takes the first one (`candidates[0]`), assuming it is the correct target.

## 3. Usage
```bash
# Convert the full dataset
python scripts/mind2web_converter.py --input data/raw/mind2web.json --output data/mind2web/canonical.jsonl

# Convert a small subset for testing (e.g., 100 flows)
python scripts/mind2web_converter.py --input data/raw/mind2web.json --output data/mind2web/canonical.jsonl --limit 100
```

## 4. Output Format
The output is a JSONL file where each line is a valid JSON object representing a full flow:

```json
{
  "id": "flow_123",
  "flow_description": "Find a flight to NYC",
  "actions": [
    {
      "type": "navigate",
      "value": "https://expedia.com"
    },
    {
      "type": "input",
      "locator": {"data-testid": "destination-input"},
      "value": "New York"
    }
  ],
  "metadata": {
    "website": "Expedia",
    "domain": "Travel"
  }
}
```

## 5. Limitations
*   **Single Candidate Assumption**: It assumes the first candidate in Mind2Web is always the best one.
*   **Static Locators**: It generates static locators (CSS/Text) which may break if the website updates. It does not generate visual locators (screenshots) for the training data itself.
