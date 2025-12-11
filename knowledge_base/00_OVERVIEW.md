# FlowAgent: High-Level Project Overview

> [!NOTE]
> **Purpose**: This file serves as the entry point for the FlowAgent Knowledge Base. It provides the context, goals, and architectural map of the project.

## 1. Project Identity

*   **Title**: FlowAgent: Fine-Tuning Specialized LLMs for Agentic Web Automation
*   **Core Objective**: To determine if a fine-tuned specialized Language Model (LLM) can predict executable UI action sequences more accurately and efficiently than prompt-only approaches using large general-purpose models.
*   **Key Innovation**: Using a **Canonical Action Schema** to standardize web interactions (Navigate, Click, Input, etc.) and fine-tuning a model to "speak" this schema fluently.

## 2. Research Questions & Hypotheses

1.  **Accuracy**: Can a fine-tuned specialized model (Gemini 2.5 Flash) match the semantic understanding of a larger model (Gemini 1.5 Pro/Flash 2.0) for web navigation?
2.  **Efficiency**: Does fine-tuning reduce latency and cost compared to large-context prompting?
3.  **Robustness**: Can a "Plan-then-Execute" architecture (Generate full plan -> Execute with Vision) handle dynamic web elements better than pure step-by-step prompting?

## 3. System Architecture

The project is divided into three main pipelines:

### A. Data Pipeline
*   **Goal**: Create high-quality training and evaluation data.
*   **Source**: Mind2Web Dataset + Manual Annotations.
*   **Process**: Raw Mind2Web traces are converted into a **Canonical Action Schema** (structured), which is then further processed into **Natural Language Plans** for training.
*   **Key File**: `src/flowagent/data/converter.py`

### B. Training Pipeline
*   **Goal**: Teach the model to generate valid action plans.
*   **Method**: Supervised Fine-Tuning (SFT) on Vertex AI.
*   **Model**: Gemini 2.5 Flash.
*   **Training Target**: A JSON list of natural language steps (e.g., `["Search for X", "Click Y"]`).
*   **Key File**: `src/flowagent/training/finetune.py`

### C. Execution & Evaluation Pipeline
*   **Goal**: Run the plans on real websites and measure success.
*   **Components**:
    *   **Flow Generator**: Generates the plan (`src/flowagent/inference/generator.py`).
    *   **Agentic Executor**: Executes the plan using vision (`src/flowagent/execution/executor.py`).
    *   **Orchestrator**: Runs the full loop (`src/flowagent/orchestration/mission.py`).
    *   **Evaluator**: Scores the results (`src/flowagent/evaluation/evaluate.py`).

## 4. Key Findings Summary

*   **Semantic Understanding**: High (Judge Score: 4.7/5). The fine-tuned model understands user intent very well.
*   **Syntactic Reliability**: **Critical Failure (0%)**. The fine-tuned model fails to generate valid JSON in every single test case, outputting natural language lists instead. This confirms the need for constrained decoding.
*   **Execution Robustness**: Mixed.
    *   ✅ **Success**: Read-only tasks (Megabus).
    *   ⏱️ **Partial**: Complex navigation (Rotten Tomatoes).
    *   ❌ **Failure**: Hidden server-side validation (Six Flags).

## 5. Real Data Example
**User Request**:
> "Generate user interaction flows for an agent with this capability: The user wants to build an agent that can search for and retrieve restaurant availability on exploretock for pickup based on location, date, time, and guest count."

**Model Output (Fine-Tuned)**:
```json
[
  "Find restaurant availability for pickup at 'Aba - Austin' for 2 guests on October 26th at 7:00 PM.",
  "Search for any available restaurant pickups in Chicago, IL, for 4 people on December 1st between 6:00 PM and 8:00 PM.",
  "Check for pickup availability at 'The Alinea Group - Roister' for 1 person tomorrow, November 15th, at 6:30 PM."
]
```

## 6. Directory Structure of Knowledge Base

This folder contains detailed documentation for each component:

*   `00_OVERVIEW.md`: This file.
*   `01_data_converter.md`: Details on the Mind2Web converter (`src/flowagent/data/converter.py`).
*   `02_training_finetune.md`: Details on the fine-tuning script (`src/flowagent/training/finetune.py`).
*   `03_inference_generator.md`: Details on the flow generator (`src/flowagent/inference/generator.py`).
*   `04_execution_executor.md`: Details on the browser automation logic (`src/flowagent/execution/executor.py`).
*   `05_orchestration_mission.md`: Details on the live execution workflow (`src/flowagent/orchestration/mission.py`).
*   `06_evaluation_evaluate.md`: Details on metrics and the LLM-as-a-Judge setup (`src/flowagent/evaluation/evaluate.py`).
*   `07_data_annotation.md`: Details on the Manual Data Annotation (Gold Set) process.
