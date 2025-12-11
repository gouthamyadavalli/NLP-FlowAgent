"""
Execution trace data structures for FlowAgent executor
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime


class TraceStatus(Enum):
    """Status of a trace step"""
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"
    LOCATOR_NOT_FOUND = "locator_not_found"
    ASSERTION_FAILED = "assertion_failed"
    NAVIGATION_ERROR = "navigation_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class TraceStep:
    """Individual step in execution trace"""
    step_index: int
    action_type: str
    locator: Optional[Dict[str, str]] = None
    value: Optional[str] = None
    status: TraceStatus = TraceStatus.SUCCESS
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    html_snapshot_path: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    duration_ms: Optional[float] = None
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'step_index': self.step_index,
            'action_type': self.action_type,
            'locator': self.locator,
            'value': self.value,
            'status': self.status.value,
            'error_message': self.error_message,
            'screenshot_path': self.screenshot_path,
            'html_snapshot_path': self.html_snapshot_path,
            'timestamp': self.timestamp,
            'duration_ms': self.duration_ms,
            'retry_count': self.retry_count,
            'metadata': self.metadata,
        }


@dataclass
class ExecutionTrace:
    """Complete execution trace for a flow"""
    flow_id: str
    flow_description: str
    steps: List[TraceStep] = field(default_factory=list)
    overall_status: TraceStatus = TraceStatus.SUCCESS
    start_time: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    end_time: Optional[str] = None
    total_duration_ms: Optional[float] = None
    success_count: int = 0
    failure_count: int = 0
    last_successful_step: int = -1
    first_failure_step: int = -1
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_step(self, step: TraceStep):
        """Add a step and update statistics"""
        self.steps.append(step)
        
        if step.status == TraceStatus.SUCCESS:
            self.success_count += 1
            self.last_successful_step = step.step_index
        else:
            self.failure_count += 1
            if self.first_failure_step == -1:
                self.first_failure_step = step.step_index
            # Mark overall as failed
            self.overall_status = step.status
    
    def finalize(self):
        """Finalize trace with end time and duration"""
        self.end_time = datetime.utcnow().isoformat()
        if self.steps:
            start = datetime.fromisoformat(self.start_time)
            end = datetime.fromisoformat(self.end_time)
            self.total_duration_ms = (end - start).total_seconds() * 1000
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'flow_id': self.flow_id,
            'flow_description': self.flow_description,
            'steps': [step.to_dict() for step in self.steps],
            'overall_status': self.overall_status.value,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'total_duration_ms': self.total_duration_ms,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'last_successful_step': self.last_successful_step,
            'first_failure_step': self.first_failure_step,
            'metadata': self.metadata,
        }
    
    def get_summary(self) -> str:
        """Get human-readable summary"""
        total = len(self.steps)
        return (
            f"Flow: {self.flow_id}\n"
            f"Status: {self.overall_status.value}\n"
            f"Steps: {self.success_count}/{total} successful\n"
            f"Duration: {self.total_duration_ms:.0f}ms\n"
            f"First failure: step {self.first_failure_step if self.first_failure_step >= 0 else 'N/A'}"
        )
