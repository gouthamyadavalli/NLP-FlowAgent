"""
Flow Generator Utility

Handles interaction with the fine-tuned Gemini model on Vertex AI.
Includes robust parsing to handle "chatty" model outputs.
"""

import re
import json
import logging
from typing import List, Optional
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

logger = logging.getLogger(__name__)

class FlowGenerator:
    def __init__(
        self,
        project_id: str = "flowagent-479123",
        location: str = "us-central1",
        endpoint_name: str = "projects/866237039190/locations/us-central1/endpoints/6037733907955187712"
    ):
        """
        Initialize the FlowGenerator.
        
        Args:
            project_id: GCP Project ID
            location: GCP Region
            endpoint_name: Resource name of the fine-tuned model endpoint
        """
        self.project_id = project_id
        self.location = location
        self.endpoint_name = endpoint_name
        
        # Initialize Vertex AI
        vertexai.init(project=project_id, location=location)
        self.model = GenerativeModel(endpoint_name)
        
    def _clean_json_string(self, text: str) -> str:
        """Extract JSON list from markdown or verbose text."""
        # Try to find JSON block
        json_match = re.search(r'```json\s*(\[.*?\])\s*```', text, re.DOTALL)
        if json_match:
            return json_match.group(1)
            
        # Try to find any list-like structure
        list_match = re.search(r'(\[.*\])', text, re.DOTALL)
        if list_match:
            return list_match.group(1)
            
        return text

    def generate_flow(self, user_summary: str) -> str:
        """
        Generate a natural language plan from a user summary.
        
        Args:
            user_summary: High-level user request (e.g., "Find flights to NY")
            
        Returns:
            A consolidated string of instructions.
        """
        prompt = f"Generate user interaction flows for an agent with this capability: {user_summary}"
        
        try:
            logger.info(f"Generating flow for: {user_summary}")
            response = self.model.generate_content(
                prompt,
                generation_config=GenerationConfig(
                    temperature=0.2,
                    max_output_tokens=8192,
                    # stop_sequences=["```"] # Optional: stop early if we just want the block
                )
            )
            raw_text = response.text
            
            # 1. Try to parse as JSON
            cleaned_text = self._clean_json_string(raw_text)
            try:
                flow_list = json.loads(cleaned_text)
                if isinstance(flow_list, list):
                    # Join list items into a single paragraph
                    return ". ".join(flow_list)
            except json.JSONDecodeError:
                pass
                
            # 2. Fallback: If not valid JSON, use the raw text but clean it up
            # The model often outputs: "Here are the flows: \n * Step 1 \n * Step 2"
            # We can strip headers and return the rest.
            logger.warning("Failed to parse JSON, using raw text fallback.")
            
            # Remove "Here are..." prefixes
            lines = raw_text.split('\n')
            content_lines = [line for line in lines if not line.lower().startswith("here is") and not line.lower().startswith("here are")]
            return "\n".join(content_lines).strip()
            
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            return f"Execute the task: {user_summary}" # Ultimate fallback
