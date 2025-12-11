#!/usr/bin/env python3
"""
Comparative Evaluation Script: Fine-tuned vs Base Gemini.
Metrics: ROUGE-L, BLEU, JSON Validity, Schema Compliance, LLM Judge.
"""

import argparse
import os
import json
import logging
import time
import statistics
from typing import List, Dict, Any, Tuple
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from rouge_score import rouge_scorer
from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# --- Metrics Functions ---

def calculate_rouge(reference: str, hypothesis: str) -> float:
    scorer = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=True)
    scores = scorer.score(reference, hypothesis)
    return scores['rougeL'].fmeasure

def calculate_bleu(reference: str, hypothesis: str) -> float:
    ref_tokens = reference.split()
    hyp_tokens = hypothesis.split()
    cc = SmoothingFunction()
    return sentence_bleu([ref_tokens], hyp_tokens, smoothing_function=cc.method1)

def check_json_validity(text: str) -> Tuple[bool, Any]:
    try:
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[0].strip()
        data = json.loads(text)
        return True, data
    except json.JSONDecodeError:
        return False, None

def check_schema_compliance(data: Any) -> bool:
    if not isinstance(data, list): return False
    if not all(isinstance(item, str) for item in data): return False
    return True

# --- LLM Judge ---

def llm_judge(model: GenerativeModel, user_summary: str, generated_flows: str, ground_truth: str) -> Dict[str, int]:
    judge_prompt = f"""
    Evaluate the Generated Output against the User Summary and Ground Truth.
    
    **User Summary**: "{user_summary}"
    **Ground Truth**: {ground_truth}
    **Generated Output**: {generated_flows}
    
    Score (1-5):
    1. **Adherence**: Follows user intent?
    2. **Realism**: Realistic instructions?
    3. **Completeness**: Covers scope?
    
    Return JSON: {{ "adherence": int, "realism": int, "completeness": int }}
    """
    try:
        response = model.generate_content(
            judge_prompt,
            generation_config=GenerationConfig(temperature=0, response_mime_type="application/json")
        )
        return json.loads(response.text)
    except:
        return {"adherence": 0, "realism": 0, "completeness": 0}

# --- Generation ---

def generate_response(model: GenerativeModel, prompt: str) -> Tuple[str, float]:
    start_time = time.time()
    full_prompt = f"Generate user interaction flows for an agent with this capability: {prompt}"
    try:
        response = model.generate_content(
            full_prompt,
            generation_config=GenerationConfig(temperature=0.2, max_output_tokens=8192)
        )
        return response.text, time.time() - start_time
    except Exception as e:
        logger.error(f"Gen failed: {e}")
        return "", 0.0

def evaluate_single_model(model: GenerativeModel, judge_model: GenerativeModel, entries: List[Dict]) -> Dict:
    results = []
    for i, entry in enumerate(entries):
        summary = entry['user_summary']
        truth_raw = entry['flows']
        truth_str = json.dumps(truth_raw)
        
        logger.info(f"  Processing {i+1}/{len(entries)}...")
        
        gen_text, latency = generate_response(model, summary)
        is_valid, gen_json = check_json_validity(gen_text)
        is_compliant = check_schema_compliance(gen_json) if is_valid else False
        gen_norm = json.dumps(gen_json) if is_valid else gen_text
        
        rouge = calculate_rouge(truth_str, gen_norm)
        bleu = calculate_bleu(truth_str, gen_norm)
        scores = llm_judge(judge_model, summary, gen_text, truth_str)
        
        results.append({
            "latency": latency, "valid_json": is_valid, "schema_compliant": is_compliant,
            "rouge": rouge, "bleu": bleu, "scores": scores, "output": gen_text
        })
        time.sleep(0.5)
        
    return {
        "avg_latency": statistics.mean([r['latency'] for r in results]),
        "validity_rate": sum(1 for r in results if r['valid_json']) / len(results) * 100,
        "compliance_rate": sum(1 for r in results if r['schema_compliant']) / len(results) * 100,
        "avg_rouge": statistics.mean([r['rouge'] for r in results]),
        "avg_bleu": statistics.mean([r['bleu'] for r in results]),
        "avg_adherence": statistics.mean([r['scores']['adherence'] for r in results]),
        "avg_realism": statistics.mean([r['scores']['realism'] for r in results]),
        "avg_completeness": statistics.mean([r['scores']['completeness'] for r in results]),
        "raw_results": results
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-id', default='flowagent-479123')
    parser.add_argument('--tuned-model', required=True)
    parser.add_argument('--base-model', default='gemini-2.5-flash')
    parser.add_argument('--input-file', default='data/processed/evaluation/test_dataset.json')
    parser.add_argument('--output-file', default='data/evidence/comparative_report.md')
    parser.add_argument('--save-results', action='store_true', default=True, help='Save detailed JSON results')
    args = parser.parse_args()
    
    vertexai.init(project=args.project_id, location='us-central1')
    
    tuned_model = GenerativeModel(args.tuned_model)
    base_model = GenerativeModel(args.base_model)
    # Use base model as judge
    judge_model = GenerativeModel(args.base_model)
    
    with open(args.input_file, 'r') as f:
        data = json.load(f)
    
    logger.info(f"Evaluating BASE MODEL on {len(data)} examples...")
    base_metrics = evaluate_single_model(base_model, judge_model, data)
    
    logger.info(f"Evaluating TUNED MODEL on {len(data)} examples...")
    tuned_metrics = evaluate_single_model(tuned_model, judge_model, data)
    
    # Report
    report = f"# Comparative Evaluation Report\n\n"
    report += f"**Date**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    
    report += "| Metric | Base Model | Tuned Model | Delta |\n|---|---|---|---|\n"
    
    metrics = [
        ("Avg Latency (s)", "avg_latency", "{:.2f}"),
        ("JSON Validity (%)", "validity_rate", "{:.1f}"),
        ("Schema Compliance (%)", "compliance_rate", "{:.1f}"),
        ("ROUGE-L", "avg_rouge", "{:.4f}"),
        ("BLEU", "avg_bleu", "{:.4f}"),
        ("Judge: Adherence", "avg_adherence", "{:.2f}"),
        ("Judge: Realism", "avg_realism", "{:.2f}"),
        ("Judge: Completeness", "avg_completeness", "{:.2f}")
    ]
    
    for label, key, fmt in metrics:
        base_val = base_metrics[key]
        tuned_val = tuned_metrics[key]
        delta = tuned_val - base_val
        report += f"| {label} | {fmt.format(base_val)} | {fmt.format(tuned_val)} | {delta:+.2f} |\n"
        
    # Ensure output directory exists
    os.makedirs(os.path.dirname(args.output_file), exist_ok=True)
        
    with open(args.output_file, 'w') as f:
        f.write(report)
    
    logger.info(f"Report saved to {args.output_file}")

    if args.save_results:
        results_file = os.path.join(os.path.dirname(args.output_file), 'evaluation_results.json')
        
        # Helper to clean metrics dict for saving (remove raw_results to avoid duplication if we nest)
        def clean_metrics(m):
            return {k: v for k, v in m.items() if k != 'raw_results'}

        detailed_results = {
            "base_model": {
                "metrics": clean_metrics(base_metrics),
                "results": base_metrics['raw_results']
            },
            "tuned_model": {
                "metrics": clean_metrics(tuned_metrics),
                "results": tuned_metrics['raw_results']
            }
        }
        
        with open(results_file, 'w') as f:
            json.dump(detailed_results, f, indent=2)
        logger.info(f"Detailed results saved to {results_file}")

if __name__ == '__main__':
    main()
