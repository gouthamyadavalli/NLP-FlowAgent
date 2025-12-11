# Knowledge Base: End-to-End Runner (`scripts/run_end_to_end.py`)

## 1. Purpose
This script is the **orchestrator** that ties the entire system together. It runs a complete "mission" from a user's high-level request to a final execution report.

## 2. Workflow Steps

1.  **Planning Phase**:
    *   Instantiates `FlowGenerator`.
    *   Calls `generator.generate_flow(task)` to get the plan from the fine-tuned model.
    *   Saves the generated plan to `executor/logs/e2e/{flow_id}/generated_plan.md`.

2.  **Execution Phase**:
    *   Instantiates `AgenticExecutor`.
    *   Calls `executor.execute_flow(plan)` to run the plan in the browser.
    *   Waits for completion.

3.  **Reporting Phase**:
    *   **Success**: If execution succeeds, it uses an LLM (`ChatGoogleGenerativeAI`) to write a "Success Report" summarizing the actions taken and results obtained.
    *   **Failure**: If execution fails, it calls `scripts.generate_bug_report.analyze_failure` to generate a "Bug Report" analyzing what went wrong (e.g., "Selector not found", "Timeout").

## 3. Key Features
*   **Automatic ID Generation**: Creates unique flow IDs based on timestamp and task name (e.g., `flow_20251117_find_bus_stops`).
*   **Dual Reporting**: Generates different reports based on outcome (Success vs. Bug Report).
*   **Asyncio**: Uses Python's `asyncio` to handle the asynchronous nature of browser automation.

## 4. Usage
```bash
# Run a task
python scripts/run_end_to_end.py --task "Find bus stops in Alanson, MI"

# Run headless (no visible browser)
python scripts/run_end_to_end.py --task "..." --headless
```

## 5. Dependencies
*   `utils.flow_generator`
*   `executor.agentic_executor`
*   `scripts.generate_bug_report`
*   `langchain_google_genai` (for report generation)
