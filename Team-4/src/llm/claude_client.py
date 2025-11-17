import os
import json
from typing import Dict, Any
from dotenv import load_dotenv
from litellm import completion

load_dotenv()


class OpenAIClient:
    def __init__(self, model: str = "openai/gpt-4o-mini"):
        """
        Initialise LiteLLM client.
        model: any LiteLLM supported model (openai/gpt-4o-mini, openai/gpt-4o, etc.)
        """
        os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
        self.model_name = model
        self.temperature = 0.7

    # --------------------------------------------------------------------- #
    # 1. Analyse ticket → structured JSON
    # --------------------------------------------------------------------- #
    def analyze_ticket(self, description: str, title: str = "") -> Dict[str, Any]:
        messages = [
            {
                "role": "system",
                "content": """You are an expert IT support analyst. 
Analyze the ticket and return **only** valid JSON (no markdown, no extra text).

Categories: Hardware, Software, Network, Access & Permissions, Email, Printing, VPN, Database, Application Error, Other
Priority: critical, high, medium, low"""
            },
            {
                "role": "user",
                "content": f"""Ticket Title: {title}
Ticket Description: {description}

Return JSON with keys:
- category
- priority
- suggested_solutions
- confidence_score (0-100)
- reasoning"""
            }
        ]

        try:
            response = completion(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature
            )
            
            result_text = response.choices[0].message.content
            result = json.loads(result_text)
            
            # Ensure all required keys exist
            defaults = {
                "category": "Other",
                "priority": "medium",
                "suggested_solutions": "",
                "confidence_score": 50,
                "reasoning": "Parsed successfully"
            }
            defaults.update(result)
            return defaults

        except Exception as e:
            print(f"Error analyzing ticket: {e}")
            return {
                "category": "Other",
                "priority": "medium",
                "suggested_solutions": "Please contact IT support.",
                "confidence_score": 0,
                "reasoning": f"Error: {e}"
            }

    # --------------------------------------------------------------------- #
    # 2. Generate detailed solution steps
    # --------------------------------------------------------------------- #
    def suggest_solution(self, ticket_info: Dict[str, Any], kb_context: str = "") -> str:
        kb_section = f"Relevant Knowledge Base:\n{kb_context}" if kb_context else ""
        
        messages = [
            {
                "role": "system",
                "content": """You are an IT support technician. 
Provide clear, step-by-step troubleshooting instructions.
Include common fixes first and mention when to escalate."""
            },
            {
                "role": "user",
                "content": f"""Category: {ticket_info.get("category", "Unknown")}
Title: {ticket_info.get("title", "")}
Description: {ticket_info.get("description", "")}
{kb_section}

Format as numbered steps (plain text)."""
            }
        ]

        try:
            response = completion(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error generating solution: {e}")
            return "Unable to generate automated solution. An IT team member will assist you shortly."

    # --------------------------------------------------------------------- #
    # 3. Quick urgency classification (single word)
    # --------------------------------------------------------------------- #
    def categorize_urgency(self, description: str) -> str:
        messages = [
            {
                "role": "system",
                "content": """Classify urgency as one word only:
- critical
- high
- medium
- low

Do NOT add punctuation or explanation."""
            },
            {
                "role": "user",
                "content": f"Issue: {description}"
            }
        ]

        try:
            response = completion(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature
            )
            result = response.choices[0].message.content.strip().lower()
            if result in {"critical", "high", "medium", "low"}:
                return result
            return "medium"
        except Exception as e:
            print(f"Error categorizing urgency: {e}")
            return "medium"