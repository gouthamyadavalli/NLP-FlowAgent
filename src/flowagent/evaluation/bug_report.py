#!/usr/bin/env python3
"""
Generate Bug Reports from Execution Traces

This script analyzes the execution logs from the agentic executor,
identifies failures, and uses an LLM to generate actionable bug reports
and fix instructions for a vibecoding tool like Lovable.
"""

import json
import os
import argparse
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

# Load environment variables
load_dotenv()

def load_traces(log_dir: Path) -> List[Dict[str, Any]]:
    """Load all trace.json files from the log directory"""
    traces = []
    if not log_dir.exists():
        print(f"❌ Log directory not found: {log_dir}")
        return traces

    for trace_file in log_dir.glob("**/trace.json"):
        try:
            with open(trace_file, 'r') as f:
                trace = json.load(f)
                traces.append(trace)
        except Exception as e:
            print(f"⚠️ Error reading {trace_file}: {e}")
    
    return traces

def analyze_failure(trace: Dict[str, Any], llm: ChatGoogleGenerativeAI) -> str:
    """Use LLM to analyze a failed trace and generate a bug report"""
    
    flow_id = trace.get("flow_id", "unknown")
    description = trace.get("flow_description", "N/A")
    error = trace.get("metadata", {}).get("error", "Unknown error")
    steps = trace.get("steps", [])
    
    # Format steps for context
    steps_context = []
    for i, step in enumerate(steps):
        status = step.get("status", "unknown")
        action = step.get("action_type", "unknown")
        steps_context.append(f"Step {i+1}: {action} - {status}")
        if status == "failed":
            steps_context.append(f"  Error: {step.get('error_message', 'N/A')}")
    
    steps_str = "\n".join(steps_context)
    
    prompt = f"""
    You are a QA Engineer analyzing a failed UI automation test.
    
    Task: "{description}"
    Flow ID: {flow_id}
    
    Execution Log:
    {steps_str}
    
    Final Error: {error}
    
    Analyze this failure and provide a concise bug report.
    
    Output Format:
    ## Bug: [Short descriptive title]
    **Severity**: [High/Medium/Low]
    **Context**: The agent tried to "{description}" but failed.
    **Root Cause**: [Explain why it failed based on the logs. Was it a selector issue? Navigation failure? Agent confusion?]
    **Fix Instruction**: [Specific instruction for a developer or AI coding tool to fix this. E.g., "Update the selector for the login button", "Handle the popup before clicking"]
    """
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        return response.content
    except Exception as e:
        return f"Error generating report: {e}"

def main():
    parser = argparse.ArgumentParser(description='Generate bug reports from traces')
    parser.add_argument('--logs', '-l', default='logs/baseline', help='Directory containing execution logs')
    parser.add_argument('--output', '-o', default='BUG_REPORT.md', help='Output markdown file')
    parser.add_argument('--model', '-m', default='gemini-flash-latest', help='LLM model to use')
    
    args = parser.parse_args()
    
    log_dir = Path(args.logs)
    output_file = Path(args.output)
    
    print(f"📂 Loading traces from: {log_dir}")
    traces = load_traces(log_dir)
    
    failed_traces = [t for t in traces if t.get("overall_status") == "failed" or not t.get("success", False)]
    print(f"📊 Found {len(traces)} total traces, {len(failed_traces)} failures.")
    
    if not failed_traces:
        print("✅ No failures found! Nothing to report.")
        return

    print(f"🤖 Initializing LLM: {args.model}")
    llm = ChatGoogleGenerativeAI(model=args.model)
    
    print("🔍 Analyzing failures...")
    reports = []
    for i, trace in enumerate(failed_traces):
        print(f"   [{i+1}/{len(failed_traces)}] Analyzing {trace.get('flow_id')}...")
        report = analyze_failure(trace, llm)
        reports.append(report)
    
    # Generate final report
    with open(output_file, 'w') as f:
        f.write(f"# 🐞 Automated Bug Report\n")
        f.write(f"**Date**: {os.popen('date').read().strip()}\n")
        f.write(f"**Total Failures**: {len(failed_traces)}\n\n")
        f.write("---\n\n")
        
        for i, report in enumerate(reports):
            f.write(f"{report}\n\n")
            f.write("---\n\n")
            
    print(f"💾 Bug report saved to: {output_file}")

if __name__ == '__main__':
    main()
