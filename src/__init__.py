"""
LLM Response Consistency Evaluation Harness

A production-ready framework for measuring LLM response consistency
across near-duplicate queries using OpenAI.
"""

__version__ = "2.0.0"
__author__ = "Ahmed Hossam"

from .evaluate_consistency import ConsistencyEvaluator
from .openai_config import OpenAIConfig, create_openai_config_from_env

__all__ = [
    "ConsistencyEvaluator",
    "OpenAIConfig",
    "create_openai_config_from_env",
]
