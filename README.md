# FlowAgent

**Fine-Tuning Specialized LLMs for Agentic Web Automation**

FlowAgent investigates whether a fine-tuned specialized Language Model (Gemini 2.5 Flash) can predict executable UI action sequences more accurately and efficiently than prompt-only approaches using large general-purpose models.

## 🚀 Quick Start

### 1. Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Add Gemini API key to .env
echo "GEMINI_API_KEY=your_key_here" > .env
```

### 2. Run End-to-End
Execute a natural language task using the fine-tuned model and agentic executor:

```bash
python main.py --task "Find a bus from New York to Boston on Megabus for tomorrow"
```

## 📂 Project Structure

The codebase has been restructured for modularity:

*   **`src/flowagent/`**: Core source code.
    *   `data/`: Data processing and conversion logic.
    *   `training/`: Model fine-tuning scripts (Vertex AI).
    *   `inference/`: Flow generation logic.
    *   `execution/`: Agentic executor (Browser-Use).
    *   `evaluation/`: Metrics and LLM-as-a-Judge.
    *   `orchestration/`: End-to-end mission runner.
*   **`data/`**: Dataset directory.
    *   `raw/`: Original Mind2Web data.
    *   `processed/`: Converted training and evaluation data.
    *   `gold/`: Manually annotated "Gold Set" flows.
*   **`knowledge_base/`**: Detailed documentation for the final report.

## 📚 Documentation

For a deep dive into the architecture, experiments, and results, please refer to the **Knowledge Base**:

*   [**00_OVERVIEW.md**](knowledge_base/00_OVERVIEW.md): High-level summary and key findings.
*   [**01_data_converter.md**](knowledge_base/01_data_converter.md): Data pipeline details.
*   [**02_training_finetune.md**](knowledge_base/02_training_finetune.md): Model training details.
*   [**03_inference_generator.md**](knowledge_base/03_inference_generator.md): Inference logic.
*   [**04_execution_executor.md**](knowledge_base/04_execution_executor.md): Execution engine details.
*   [**05_orchestration_mission.md**](knowledge_base/05_orchestration_mission.md): Orchestration details.
*   [**06_evaluation_evaluate.md**](knowledge_base/06_evaluation_evaluate.md): Evaluation metrics.
*   [**07_data_annotation.md**](knowledge_base/07_data_annotation.md): Manual data annotation process.

## 📊 Key Findings

*   **Semantic Understanding**: **High (4.7/5 Judge Score)**. The fine-tuned model understands user intent very well and generates logically correct plans.
*   **Syntactic Reliability**: **Critical Failure (0% JSON Validity)**. The model fails to generate valid JSON, defaulting to natural language lists.
*   **Recommendation**: Use **constrained decoding** or a hybrid approach (LLM for logic, Code for formatting).

## 🧪 Reproducibility & Evidence

We have generated comprehensive evidence to support these findings:

*   **`data/evidence/comparative_report.md`**: Summary of metrics (Latency, ROUGE, BLEU, Judge Scores).
*   **`data/evidence/evaluation_results.json`**: Raw evaluation data including generated flows and ground truth.
*   **`data/evidence/megabus_success/`**: Logs and trace of a successful read-only task.
*   **`data/evidence/sixflags_failure/`**: Logs and **Bug Report** for a failed task (server-side validation).

---
*Created December 2025*
