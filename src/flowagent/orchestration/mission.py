#!/usr/bin/env python3
"""
End-to-End Execution Script

1. Takes a high-level user request.
2. Generates a plan using the Fine-tuned Gemini Model.
3. Executes the plan using the Agentic Executor (browser-use).
"""

import sys
import argparse
import asyncio
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from flowagent.inference.generator import FlowGenerator
from flowagent.execution.executor import AgenticExecutor

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

async def main():
    parser = argparse.ArgumentParser(description='Run End-to-End FlowAgent')
    parser.add_argument('--task', '-t', required=True, help='User task description')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--model', default='gemini-2.0-flash-exp', help='Model for the executor agent')
    args = parser.parse_args()
    
    # Generate a flow ID from the task if not provided
    import re
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    sanitized_task = re.sub(r'[^a-zA-Z0-9]', '_', args.task[:30])
    flow_id = f"flow_{timestamp}_{sanitized_task}"
    
    # 1. Generate Plan
    logger.info(f"🚀 Starting End-to-End Execution: {flow_id}")
    logger.info("Phase 1: Planning with Fine-tuned Model...")
    
    generator = FlowGenerator()
    plan = generator.generate_flow(args.task)
    
    logger.info(f"\n📋 Generated Plan:\n{plan}\n")
    
    # Setup log directory
    log_dir = Path(f"logs/e2e/{flow_id}")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Save the generated plan
    with open(log_dir / "generated_plan.md", "w") as f:
        f.write(f"# Generated Flow Plan\n\n")
        f.write(f"**Task**: {args.task}\n")
        f.write(f"**Flow ID**: {flow_id}\n")
        f.write(f"**Date**: {timestamp}\n\n")
        f.write(f"## Plan\n{plan}\n")
    
    # 2. Execute Plan
    logger.info("Phase 2: Executing with Agentic Executor...")
    
    # Construct a flow object compatible with AgenticExecutor
    flow = {
        "id": flow_id,
        "flow_description": plan,
        "actions": [] # The description drives the agent
    }
    
    executor = AgenticExecutor(
        model=args.model,
        headless=args.headless,
        log_dir=Path("logs/e2e")
    )
    
    result = await executor.execute_flow(flow)
    
    if result.success:
        logger.info("\n✅ Mission Accomplished!")
        
        # Generate Success Report
        logger.info("📊 Generating Success Report...")
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            # Initialize LLM for reporting
            report_llm = ChatGoogleGenerativeAI(model=args.model)
            
            # Convert result to trace dict
            trace_dict = result.trace.to_dict()
            
            # Create success report prompt
            steps_context = []
            for i, step in enumerate(trace_dict.get("steps", [])):
                action = step.get("action_type", "unknown")
                steps_context.append(f"Step {i+1}: {action}")
            
            steps_str = "\n".join(steps_context)
            
            prompt = f"""
            You are documenting a successful UI automation test.
            
            Task: "{args.task}"
            Flow ID: {flow_id}
            
            Execution Log:
            {steps_str}
            
            Final Result: {trace_dict.get('metadata', {}).get('final_result', 'Task completed')}
            
            Create a concise success report documenting what was accomplished.
            
            Output Format:
            ## Success Report: [Short descriptive title]
            **Status**: ✅ Completed Successfully
            **Task**: {args.task}
            **Duration**: [X] seconds
            **Steps Executed**: [N]
            
            ### What Was Accomplished
            [Brief summary of what the agent did and what results were obtained]
            
            ### Key Actions
            - [List 3-5 key actions taken]
            
            ### Results
            [Summary of final results/data obtained]
            """
            
            response = report_llm.invoke([{"role": "user", "content": prompt}])
            report = response.content
            
            # Save report
            report_path = log_dir / 'success_report.md'
            with open(report_path, 'w') as f:
                f.write(report)
                
            logger.info(f"📝 Success report saved to: {report_path}")
            
        except Exception as e:
            logger.error(f"Failed to generate success report: {e}")
    else:
        logger.info(f"\n❌ Mission Failed: {result.error_message}")
        
        # Generate Bug Report
        logger.info("🐞 Generating Bug Report...")
        try:
            from flowagent.evaluation.bug_report import analyze_failure
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            # Initialize LLM for reporting
            report_llm = ChatGoogleGenerativeAI(model=args.model)
            
            # Convert result to trace dict format expected by analyzer
            trace_dict = result.trace.to_dict()
            
            # Analyze
            report = analyze_failure(trace_dict, report_llm)
            
            # Save report
            report_path = log_dir / 'bug_report.md'
            with open(report_path, 'w') as f:
                f.write(report)
                
            logger.info(f"📝 Bug report saved to: {report_path}")
            logger.info(f"\n--- Report Preview ---\n{report}\n----------------------")
            
        except Exception as e:
            logger.error(f"Failed to generate bug report: {e}")
        
    logger.info(f"Trace saved to: {log_dir / 'trace.json'}")

if __name__ == '__main__':
    asyncio.run(main())
