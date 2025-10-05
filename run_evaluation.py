#!/usr/bin/env python3
"""
Main entry point for running LLM consistency evaluation.

Author: Ahmed Hossam

Usage:
    python run_evaluation.py
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from evaluate_consistency import main

if __name__ == "__main__":
    main()
