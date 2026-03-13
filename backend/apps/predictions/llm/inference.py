"""
Advanced prediction layer mixing LLM insights (OpenAI) with structured PyTorch analysis
"""

import os
from typing import Dict, Any, List

import openai
from django.conf import settings

# In production, use managed identity or key vault
openai.api_key = os.getenv("OPENAI_API_KEY", settings.AZURE_OPENAI_KEY)


class LLMPredictionEnsemble:
    """
    Combines numerical sports data with semantic insights from LLMs.
    Takes NLTK-processed news feeds and matches them against model outputs.
    """

    def __init__(self, model_name: str = "gpt-4-turbo"):
        self.model = model_name

    def analyze_match_context(
        self, team_a: str, team_b: str, recent_news: List[str]
    ) -> Dict[str, Any]:
        """
        Uses an LLM to derive a sentiment & qualitative score for teams.
        """
        prompt = (
            f"You are a sports analyst. Analyze the upcoming PSL match between {team_a} and {team_b}.\n"
            f"Recent news context:\n{chr(10).join(recent_news)}\n\n"
            "Provide a probability of Team A winning based purely on qualitative factors."
        )

        response = openai.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You output JSON with format: {'win_prob_a': 0.0, 'insights': ''}",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )

        # Parse response safely in prod
        return response.choices[0].message.content
