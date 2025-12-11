# Knowledge Base: Flow Generator (`utils/flow_generator.py`)

## 1. Purpose
The `FlowGenerator` class is the **inference interface** for the fine-tuned model. It abstracts away the complexity of calling Vertex AI, handling prompts, and parsing the often-messy output from the LLM into structured data.

## 2. Core Logic

### A. Prompt Construction
It uses a fixed prompt template to ensure consistency with the training data:
> `"Generate user interaction flows for an agent with this capability: {user_summary}"`

### B. Robust Parsing (`_clean_json_string`)
LLMs (even fine-tuned ones) often output "chatty" text alongside the JSON, such as "Here is the plan you asked for: ```json ... ```".

The `_clean_json_string` method implements a fallback strategy:
1.  **Regex Extraction**: Looks for a markdown code block ` ```json ... ``` `.
2.  **List Extraction**: Looks for the outermost square brackets `[...]`.
3.  **Raw Text Cleaning**: If JSON parsing fails, it attempts to strip known prefixes (e.g., "Here is...") and return the raw lines.

### C. Error Handling
If generation fails completely (exception), it returns a **fallback plan**:
> `"Execute the task: {user_summary}"`
This allows the agentic executor to attempt a "zero-shot" execution using just the high-level goal, rather than crashing.

## 3. Configuration
*   **Endpoint**: Hardcoded to `projects/866237039190/locations/us-central1/endpoints/6037733907955187712`.
*   **Generation Config**:
    *   `temperature`: 0.2 (Low temperature for more deterministic/focused output).
    *   `max_output_tokens`: 8192 (High limit to allow for long, multi-step plans).

## 4. Usage Example
```python
from utils.flow_generator import FlowGenerator

generator = FlowGenerator()
user_request = "The user wants to build an agent that can search for and retrieve restaurant availability on exploretock..."
plan_string = generator.generate_flow(user_request)

# The generator parses the JSON list:
# ["Find restaurant availability...", "Search for..."]
# And returns a consolidated string:
# "Find restaurant availability for pickup at 'Aba - Austin' for 2 guests... . Search for any available restaurant pickups..."
```
