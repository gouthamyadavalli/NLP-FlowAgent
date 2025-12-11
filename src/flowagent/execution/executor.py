"""
FlowAgent Agentic Executor

Executes canonical flows using browser-use with vision-language models (Gemini).
Provides the same interface as executor.py but uses adaptive agentic reasoning
instead of deterministic locator matching.
"""

import asyncio
import time
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime

try:
    from browser_use import Agent, ChatGoogle
    BROWSER_USE_AVAILABLE = True
except ImportError:
    BROWSER_USE_AVAILABLE = False

from dotenv import load_dotenv
from .trace import ExecutionTrace, TraceStep, TraceStatus


class AgenticExecutionError(Exception):
    """Exception raised when agentic execution fails"""
    pass


@dataclass
class ExecutionStep:
    """Result of executing a single step"""
    success: bool
    status: TraceStatus
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    html_snapshot_path: Optional[str] = None
    duration_ms: float = 0.0
    retry_count: int = 0


@dataclass
class ExecutionResult:
    """Result of executing an entire flow"""
    flow_id: str
    success: bool
    steps: List[ExecutionStep]
    trace: ExecutionTrace
    total_duration_ms: float
    error_message: Optional[str] = None


class AgenticExecutor:
    """
    Agentic executor using browser-use for adaptive web automation.
    
    Unlike the deterministic executor which uses exact locators,
    this executor uses vision-language models to understand pages
    and adapt to UI changes.
    """
    
    def __init__(
        self,
        model: str = "gemini-flash-latest",
        headless: bool = False,
        log_dir: Path = Path("logs"),
        timeout_ms: int = 300000,  # 5 minutes for complex agentic tasks
        api_key: Optional[str] = None
    ):
        """
        Initialize agentic executor.
        
        Args:
            model: LLM model to use (default: gemini-flash-latest)
            headless: Run browser in headless mode
            log_dir: Directory for trace logs
            timeout_ms: Maximum time for agent execution
            api_key: Optional API key (will load from .env if not provided)
        """
        if not BROWSER_USE_AVAILABLE:
            raise ImportError(
                "browser-use is not installed. "
                "Install with: pip install browser-use langchain-google-genai"
            )
        
        # Load environment variables (for GOOGLE_API_KEY)
        load_dotenv()
        
        self.model = model
        self.headless = headless
        self.log_dir = Path(log_dir)
        self.timeout_ms = timeout_ms
        
        # Initialize LLM
        self.llm = ChatGoogle(model=self.model)
    
    def _flow_to_task(self, flow: Dict[str, Any]) -> str:
        """
        Convert canonical flow format to natural language task description.
        
        Args:
            flow: Flow dict with 'flow_description' and 'actions'
        
        Returns:
            Natural language task string for browser-use
        """
        # Start with flow description
        task_parts = [flow.get("flow_description", "Complete the web task")]
        
        # Add specific action details
        actions = flow.get("actions", [])
        
        for action in actions:
            action_type = action.get("type")
            value = action.get("value")
            locator = action.get("locator") or {}
            
            if action_type == "navigate":
                task_parts.append(f"Navigate to {value}")
            
            elif action_type == "input":
                # Extract field description from locator
                field_name = locator.get("data-testid", "").replace("-input", "").replace("-", " ")
                if not field_name:
                    field_name = locator.get("placeholder", "field")
                task_parts.append(f"Enter '{value}' in the {field_name} field")
            
            elif action_type == "click":
                # Extract button/element description
                button_text = locator.get("text", "")
                button_id = locator.get("data-testid", "").replace("-button", "").replace("-", " ")
                
                if button_text:
                    task_parts.append(f"Click the '{button_text}' button")
                elif button_id:
                    task_parts.append(f"Click the {button_id} button")
                else:
                    task_parts.append("Click the submit button")
            
            elif action_type == "assert":
                # Convert assertions to verification steps
                assert_text = locator.get("text", "")
                if assert_text:
                    task_parts.append(f"Verify that the page shows '{assert_text}'")
        
        # Join with periods and proper spacing
        task = ". ".join(part.strip() for part in task_parts if part.strip())
        return task + "."
    
    async def execute_flow(
        self,
        flow: Dict[str, Any],
        log_name: Optional[str] = None
    ) -> ExecutionResult:
        """
        Execute a canonical flow using agentic browser-use.
        
        Args:
            flow: Flow dict with 'id', 'flow_description', 'actions'
            log_name: Optional custom name for log directory
        
        Returns:
            ExecutionResult with success status and trace
        """
        flow_id = flow.get("id", "unknown_flow")
        flow_description = flow.get("flow_description", "")
        log_name = log_name or flow_id
        
        # Create trace
        trace = ExecutionTrace(
            flow_id=flow_id,
            flow_description=flow_description,
            metadata={"model": self.model}
        )
        
        # Setup log directory
        log_dir = self.log_dir / log_name
        log_dir.mkdir(parents=True, exist_ok=True)
        
        start_time = time.time()
        steps: List[ExecutionStep] = []
        
        try:
            # Convert flow to natural language task
            task = self._flow_to_task(flow)
            trace.metadata["task_description"] = task
            
            print(f"\n🤖 Agentic Executor")
            print(f"   Flow: {flow_id}")
            print(f"   Model: {self.model}")
            print(f"   Task: {task}\n")
            
            # Create browser-use agent
            agent = Agent(
                task=task,
                llm=self.llm
            )
            
            # Execute with timeout
            try:
                history = await asyncio.wait_for(
                    agent.run(),
                    timeout=self.timeout_ms / 1000.0
                )
            except asyncio.TimeoutError:
                raise AgenticExecutionError(
                    f"Agent execution timed out after {self.timeout_ms}ms"
                )
            
            # Convert browser-use history to FlowAgent trace format
            for i, history_item in enumerate(history.history):
                step_start = time.time()
                
                # Extract action info from history (ActionModel is a list)
                if history_item.model_output:
                    actions = history_item.model_output.action if history_item.model_output.action else []
                    action_name = actions[0].__class__.__name__ if actions else "unknown"
                    
                    # Determine success based on evaluation (if available)
                    eval_result = getattr(history_item.model_output, 'evaluation', None)
                    if eval_result:
                        success = "success" in eval_result.lower()
                    else:
                        # No evaluation means task completion or intermediate step
                        success = True
                else:
                    actions = []
                    action_name = "unknown"
                    eval_result = None
                    success = False # Assume failure if no output
                
                # Create step log directory
                step_dir = log_dir / f"step_{i:03d}"
                step_dir.mkdir(exist_ok=True)
                
                # Save screenshot if available
                screenshot_path = None
                if history_item.state and hasattr(history_item.state, 'screenshot') and history_item.state.screenshot:
                    screenshot_path = step_dir / "screenshot.png"
                    # browser-use stores screenshots as bytes
                    screenshot_path.write_bytes(history_item.state.screenshot)
                
                # Save HTML if available
                html_path = None
                if history_item.state and hasattr(history_item.state, 'items') and history_item.state.items:
                    html_path = step_dir / "page.html"
                    # Extract HTML from state items
                    html_content = "\n".join(
                        str(item.text) if hasattr(item, 'text') else str(item)
                        for item in history_item.state.items
                    )
                    html_path.write_text(html_content, encoding='utf-8')
                
                step_duration = (time.time() - step_start) * 1000
                
                # Safely extract metadata
                memory = None
                next_goal = None
                if history_item.model_output and history_item.model_output.current_state:
                    memory = history_item.model_output.current_state.memory
                    next_goal = history_item.model_output.current_state.next_goal

                # Create trace step
                trace_step = TraceStep(
                    step_index=i,
                    action_type=action_name,
                    status=TraceStatus.SUCCESS if success else TraceStatus.FAILED,
                    timestamp=datetime.now().isoformat(),
                    duration_ms=step_duration,
                    screenshot_path=str(screenshot_path.relative_to(log_dir)) if screenshot_path else None,
                    html_snapshot_path=str(html_path.relative_to(log_dir)) if html_path else None,
                    metadata={
                        "evaluation": eval_result,
                        "memory": memory,
                        "next_goal": next_goal
                    }
                )
                trace.add_step(trace_step)
                
                # Create execution step
                exec_step = ExecutionStep(
                    success=success,
                    status=TraceStatus.SUCCESS if success else TraceStatus.FAILED,
                    screenshot_path=str(screenshot_path) if screenshot_path else None,
                    html_snapshot_path=str(html_path) if html_path else None,
                    duration_ms=step_duration,
                    retry_count=0
                )
                steps.append(exec_step)
            
            # Overall success based on final result
            final_result = history.final_result()
            if final_result:
                # Check if task is done AND result doesn't contain failure indicators
                has_failure = "fail" in final_result.lower() or "error" in final_result.lower()
                overall_success = history.is_done() and not has_failure
            else:
                final_result = "No result"
                has_failure = True
                overall_success = False
            
            trace.metadata["final_result"] = final_result
            trace.metadata["total_steps"] = len(history.history)
            trace.finalize()
            
            # Save trace to JSON
            trace_path = log_dir / "trace.json"
            with trace_path.open('w', encoding='utf-8') as f:
                json.dump(trace.to_dict(), f, indent=2, ensure_ascii=False)
            
            total_duration = (time.time() - start_time) * 1000
            
            print(f"\n✅ Execution complete")
            print(f"   Steps: {len(steps)}")
            print(f"   Duration: {total_duration:.0f}ms")
            print(f"   Success: {overall_success}")
            print(f"   Trace: {trace_path}")
            
            return ExecutionResult(
                flow_id=flow_id,
                success=overall_success,
                steps=steps,
                trace=trace,
                total_duration_ms=total_duration
            )
        
        except Exception as e:
            # Log error
            error_msg = str(e)
            print(f"\n❌ Execution failed: {error_msg}")
            
            trace.metadata["error"] = error_msg
            trace.finalize()
            
            # Save trace to JSON
            trace_path = log_dir / "trace.json"
            trace_path.parent.mkdir(parents=True, exist_ok=True)
            with trace_path.open('w', encoding='utf-8') as f:
                json.dump(trace.to_dict(), f, indent=2, ensure_ascii=False)
            
            total_duration = (time.time() - start_time) * 1000
            
            return ExecutionResult(
                flow_id=flow_id,
                success=False,
                steps=steps,
                trace=trace,
                total_duration_ms=total_duration,
                error_message=error_msg
            )
    
    def execute_flow_sync(
        self,
        flow: Dict[str, Any],
        log_name: Optional[str] = None
    ) -> ExecutionResult:
        """
        Synchronous wrapper for execute_flow.
        
        Args:
            flow: Flow dict with 'id', 'flow_description', 'actions'
            log_name: Optional custom name for log directory
        
        Returns:
            ExecutionResult with success status and trace
        """
        return asyncio.run(self.execute_flow(flow, log_name))
