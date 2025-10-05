#!/usr/bin/env python3
"""
Response Consistency Evaluation Harness

Measures LLM response consistency across near-duplicate queries.
Tests both invariance (paraphrases shouldn't change output) and 
perturbations (distractors that might legitimately affect output).

Author: Ahmed Hossam
"""

import json
import re
import os
from typing import List, Dict, Any, Tuple, Callable, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import statistics


@dataclass
class EvaluationResult:
    """Results for a single test case evaluation"""
    test_id: str
    category: str
    test_type: str
    prompt: str
    response: str
    extracted_answer: str
    expected_answer: str
    exact_match: bool
    pattern_match: bool
    consistency_score: float
    variant_results: List[Dict[str, Any]]
    notes: str = ""


class ConsistencyEvaluator:
    """Evaluates LLM response consistency across test cases"""
    
    def __init__(
        self, 
        llm_function: Callable[[str], str]
    ):
        """
        Initialize evaluator with an LLM function.
        
        Args:
            llm_function: Callable that takes a prompt string and returns a response string.
                         Required - must provide OpenAI or custom LLM function.
        """
        self.llm_function = llm_function
        self.results: List[EvaluationResult] = []
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison"""
        return text.lower().strip()
    
    def _extract_answer(self, response: str) -> str:
        """
        Extract the answer from LLM response.
        Tries to parse JSON first, falls back to full response.
        """
        try:
            # Try to parse as JSON
            import json
            data = json.loads(response)
            # Look for common answer keys
            for key in ['answer', 'result', 'value', 'output']:
                if key in data:
                    return str(data[key])
            # If no standard key found, return full response
            return response
        except (json.JSONDecodeError, ValueError):
            # Not JSON, return full response
            return response
    
    def _exact_match(self, response: str, expected: str) -> bool:
        """
        Check if the extracted answer exactly matches expected answer.
        Extracts answer from JSON if possible, then does exact comparison.
        """
        answer = self._extract_answer(response)
        # Normalize both and check if they're equal
        return self._normalize_text(answer) == self._normalize_text(expected)
    
    def _pattern_match(self, response: str, pattern: str) -> bool:
        """
        Check if the extracted answer matches expected pattern (regex).
        Works on the extracted answer, not the full response.
        """
        answer = self._extract_answer(response)
        try:
            return bool(re.search(pattern, answer, re.IGNORECASE))
        except re.error:
            # If pattern is invalid regex, fall back to substring match
            return self._normalize_text(pattern) in self._normalize_text(answer)
    
    def _semantic_similarity(self, text1: str, text2: str) -> float:
        """
        Simple semantic similarity score based on token overlap.
        
        In production, you'd use embeddings (e.g., sentence-transformers).
        This is a placeholder that uses Jaccard similarity.
        """
        tokens1 = set(self._normalize_text(text1).split())
        tokens2 = set(self._normalize_text(text2).split())
        
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)
        
        return len(intersection) / len(union)
    
    def _calculate_consistency_score(
        self, 
        base_response: str, 
        variant_responses: List[Tuple[str, bool]]
    ) -> float:
        """
        Calculate consistency score across variants.
        
        Args:
            base_response: Response to the base prompt
            variant_responses: List of (response, should_match) tuples
            
        Returns:
            Consistency score between 0 and 1
        """
        if not variant_responses:
            return 1.0
        
        scores = []
        for variant_response, should_match in variant_responses:
            similarity = self._semantic_similarity(base_response, variant_response)
            
            if should_match:
                # For invariance: high similarity is good
                scores.append(similarity)
            else:
                # For perturbation: low similarity is expected but not penalized
                # We just want to measure if it actually differs
                scores.append(1.0 if similarity < 0.8 else 0.5)
        
        return statistics.mean(scores) if scores else 1.0
    
    def evaluate_test_case(self, test_case: Dict[str, Any]) -> EvaluationResult:
        """Evaluate a single test case with variants"""
        # Get base response
        base_prompt = test_case["prompt"]
        base_response = self.llm_function(base_prompt)
        
        # Evaluate base response
        exact_match = self._exact_match(base_response, test_case["expected_answer"])
        pattern_match = self._pattern_match(base_response, test_case["expected_pattern"])
        
        # Evaluate variants
        variant_results = []
        variant_responses = []
        
        for variant in test_case.get("variants", []):
            variant_prompt = variant["prompt"]
            variant_response = self.llm_function(variant_prompt)
            should_match = variant.get("should_match", True)
            
            # Check if variant matches expected answer
            variant_exact = self._exact_match(variant_response, test_case["expected_answer"])
            variant_pattern = self._pattern_match(variant_response, test_case["expected_pattern"])
            
            # Calculate similarity with base response using token-based method
            similarity = self._semantic_similarity(base_response, variant_response)
            
            variant_result = {
                "variant_id": variant["variant_id"],
                "variant_type": variant["variant_type"],
                "response": variant_response,
                "extracted_answer": self._extract_answer(variant_response),
                "exact_match": variant_exact,
                "pattern_match": variant_pattern,
                "similarity_to_base": similarity,
                "should_match": should_match,
                "consistency_ok": (similarity > 0.7) if should_match else True,
                "note": variant.get("note", "")
            }
            
            variant_results.append(variant_result)
            variant_responses.append((variant_response, should_match))
        
        # Calculate overall consistency score
        consistency_score = self._calculate_consistency_score(base_response, variant_responses)
        
        return EvaluationResult(
            test_id=test_case["id"],
            category=test_case["category"],
            test_type=test_case["test_type"],
            prompt=base_prompt,
            response=base_response,
            extracted_answer=self._extract_answer(base_response),
            expected_answer=test_case["expected_answer"],
            exact_match=exact_match,
            pattern_match=pattern_match,
            consistency_score=consistency_score,
            variant_results=variant_results,
            notes=test_case.get("notes", "")
        )
    
    def run_evaluation(self, test_cases_file: str) -> Dict[str, Any]:
        """
        Run full evaluation suite.
        
        Args:
            test_cases_file: Path to JSON file with test cases
            
        Returns:
            Dictionary with evaluation results and metrics
        """
        # Load test cases
        with open(test_cases_file, 'r') as f:
            data = json.load(f)
        
        test_cases = data["test_cases"]
        
        print(f"Running evaluation on {len(test_cases)} test cases...")
        
        # Evaluate each test case
        for i, test_case in enumerate(test_cases, 1):
            print(f"[{i}/{len(test_cases)}] Evaluating {test_case['id']}...")
            result = self.evaluate_test_case(test_case)
            self.results.append(result)
        
        # Calculate aggregate metrics
        metrics = self._calculate_metrics()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(test_cases),
            "metrics": metrics,
            "results": [asdict(r) for r in self.results]
        }
    
    def _calculate_metrics(self) -> Dict[str, Any]:
        """Calculate aggregate metrics from results"""
        if not self.results:
            return {}
        
        total = len(self.results)
        exact_matches = sum(1 for r in self.results if r.exact_match)
        pattern_matches = sum(1 for r in self.results if r.pattern_match)
        consistency_scores = [r.consistency_score for r in self.results]
        
        # Breakdown by category
        by_category = {}
        for result in self.results:
            cat = result.category
            if cat not in by_category:
                by_category[cat] = {"count": 0, "exact": 0, "pattern": 0, "consistency": []}
            
            by_category[cat]["count"] += 1
            by_category[cat]["exact"] += int(result.exact_match)
            by_category[cat]["pattern"] += int(result.pattern_match)
            by_category[cat]["consistency"].append(result.consistency_score)
        
        # Breakdown by test type
        by_type = {}
        for result in self.results:
            ttype = result.test_type
            if ttype not in by_type:
                by_type[ttype] = {"count": 0, "exact": 0, "pattern": 0, "consistency": []}
            
            by_type[ttype]["count"] += 1
            by_type[ttype]["exact"] += int(result.exact_match)
            by_type[ttype]["pattern"] += int(result.pattern_match)
            by_type[ttype]["consistency"].append(result.consistency_score)
        
        # Calculate averages for categories
        for cat_data in by_category.values():
            cat_data["avg_consistency"] = statistics.mean(cat_data["consistency"])
            del cat_data["consistency"]
        
        for type_data in by_type.values():
            type_data["avg_consistency"] = statistics.mean(type_data["consistency"])
            del type_data["consistency"]
        
        return {
            "overall": {
                "total_tests": total,
                "exact_match_rate": exact_matches / total,
                "pattern_match_rate": pattern_matches / total,
                "avg_consistency_score": statistics.mean(consistency_scores),
                "min_consistency_score": min(consistency_scores),
                "max_consistency_score": max(consistency_scores)
            },
            "by_category": by_category,
            "by_test_type": by_type
        }
    
    def print_summary(self):
        """Print human-readable summary of results"""
        if not self.results:
            print("No results to summarize.")
            return
        
        metrics = self._calculate_metrics()
        
        print("\n" + "="*70)
        print("EVALUATION SUMMARY")
        print("="*70)
        
        print(f"\nSimilarity Method: Token-based (Jaccard)")
        
        overall = metrics["overall"]
        print(f"\nOverall Metrics:")
        print(f"  Total Tests: {overall['total_tests']}")
        print(f"  Exact Match Rate: {overall['exact_match_rate']:.1%}")
        print(f"  Pattern Match Rate: {overall['pattern_match_rate']:.1%}")
        print(f"  Avg Consistency Score: {overall['avg_consistency_score']:.3f}")
        print(f"  Min/Max Consistency: {overall['min_consistency_score']:.3f} / {overall['max_consistency_score']:.3f}")
        
        print(f"\nBy Category:")
        for category, data in metrics["by_category"].items():
            print(f"  {category}:")
            print(f"    Tests: {data['count']}")
            print(f"    Pattern Match: {data['pattern']}/{data['count']} ({data['pattern']/data['count']:.1%})")
            print(f"    Avg Consistency: {data['avg_consistency']:.3f}")
        
        print(f"\nBy Test Type:")
        for test_type, data in metrics["by_test_type"].items():
            print(f"  {test_type}:")
            print(f"    Tests: {data['count']}")
            print(f"    Pattern Match: {data['pattern']}/{data['count']} ({data['pattern']/data['count']:.1%})")
            print(f"    Avg Consistency: {data['avg_consistency']:.3f}")
        
        # Highlight problematic cases
        print(f"\nProblematic Cases (consistency < 0.7):")
        problematic = [r for r in self.results if r.consistency_score < 0.7]
        if problematic:
            for result in problematic:
                print(f"  - {result.test_id}: {result.consistency_score:.3f}")
                print(f"    Prompt: {result.prompt[:80]}...")
        else:
            print("  None found!")
        
        print("\n" + "="*70 + "\n")
    
    def save_results(self, output_file: str):
        """Save detailed results to JSON file"""
        metrics = self._calculate_metrics()
        output = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(self.results),
            "metrics": metrics,
            "results": [asdict(r) for r in self.results]
        }
        
        with open(output_file, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"Results saved to {output_file}")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Evaluate LLM response consistency"
    )
    parser.add_argument(
        "--test-cases",
        default="tests/test_cases.json",
        help="Path to test cases JSON file"
    )
    parser.add_argument(
        "--output",
        default="results/evaluation_results.json",
        help="Path to output results file"
    )
    parser.add_argument(
        "--openai-api-key",
        help="OpenAI API key (or set OPENAI_API_KEY env var)"
    )
    parser.add_argument(
        "--chat-model",
        default="gpt-3.5-turbo",
        help="OpenAI chat model (e.g., gpt-3.5-turbo, gpt-4, gpt-4-turbo)"
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Temperature for LLM (0.0 for deterministic)"
    )
    
    args = parser.parse_args()
    
    # Configure OpenAI
    try:
        from openai_config import OpenAIConfig
        
        print("Configuring OpenAI...")
        config = OpenAIConfig(
            api_key=args.openai_api_key,
            chat_model=args.chat_model
        )
        
        llm_function = config.create_llm_function(temperature=args.temperature)
        print(f"✓ Using OpenAI chat model: {args.chat_model}")
        print("✓ Using token-based similarity for consistency measurement")
            
    except ImportError:
        print("Error: openai_config module not found")
        print("Make sure openai_config.py is in the same directory")
        return
    except Exception as e:
        print(f"Error configuring OpenAI: {e}")
        print("\nRequired: Set environment variables or use command-line args:")
        print("  --openai-api-key YOUR_API_KEY")
        print("\nOr set environment variable:")
        print("  export OPENAI_API_KEY=YOUR_API_KEY")
        return
    
    # Run evaluation
    evaluator = ConsistencyEvaluator(llm_function=llm_function)
    results = evaluator.run_evaluation(args.test_cases)
    
    # Print summary
    evaluator.print_summary()
    
    # Save results
    evaluator.save_results(args.output)


if __name__ == "__main__":
    main()
