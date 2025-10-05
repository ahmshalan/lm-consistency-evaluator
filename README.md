# LLM Response Consistency Evaluation Harness

A **production-ready** framework for measuring LLM response consistency across near-duplicate queries, powered by OpenAI.

**Author:** Ahmed Hossam

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Code style: professional](https://img.shields.io/badge/code%20style-professional-brightgreen.svg)](#)

## Architecture

![LLM Consistency Evaluation Architecture](assets/llm-consistency-arch.png)

> **⚡ Super Quick Start:** `./start.sh` (does setup + run in one command!)

## Overview

This evaluation harness identifies flaky answers on near-duplicate queries by testing:
- **Invariance**: Paraphrases, typos, and noise that shouldn't change answers
- **Perturbations**: Order changes and distractors that might legitimately affect outputs
- **Semantic Similarity**: Token-based or embedding-based consistency measurement

**Domain Focus:** Real-world test cases target **auditing, invoice processing, and notice period detection** - critical tasks in financial compliance and contract management with high-stakes accuracy requirements.

**Features:**
- ✅ OpenAI integration with enforced JSON responses
- ✅ True exact match validation (avoids false positives)
- ✅ Hand-curated test set (12 cases: 50% synthetic, 50% real-world)
- ✅ Multiple scoring metrics (exact match, regex patterns, token-based similarity)
- ✅ Professional project structure
- ✅ One-command setup and execution
- ✅ Production-ready code

## Quick Start

### ⚡ One-Command Start (Easiest)

```bash
# Does setup + run in one command!
./start.sh

# First time: Creates .env, then you add your API key and run again
# Subsequent times: Just runs the evaluation
```

### Easy Setup (Alternative)

```bash
# 1. Run setup script (creates venv, installs dependencies, creates .env)
./setup.sh

# 2. Edit .env file and add your OpenAI API key
nano .env

# 3. Run evaluation
./run.sh
```

### Manual Setup

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
export OPENAI_API_KEY="your-api-key"

# 4. Run evaluation
python3 run_evaluation.py
```

### Running Evaluation

```bash
# Easiest: One command does everything (setup + run)
./start.sh

# Or use separate scripts
./run.sh                      # Run evaluation
./run.sh --chat-model gpt-4   # Use GPT-4
./run.sh --chat-model gpt-4o-mini  # Fast & cheap

# Or run Python directly
python3 run_evaluation.py \
  --test-cases tests/test_cases.json \
  --output results/my_results.json
```

**Note:** OpenAI API key required. Get yours at: https://platform.openai.com/api-keys

## Test Set Design

### Composition (12 test cases)

**Synthetic Cases (50% - 6 cases):**
- Mathematical reasoning (word problems)
- Entity extraction (structured text parsing)
- Classification (sentiment analysis)
- Date/time reasoning
- Invariance test (paraphrases/typos)
- Perturbation test (order/distractors)

**Real-World Edge Cases (50% - 6 cases):**
- Notice period extraction from contract clauses
- Multi-step invoice validation and auditing
- Materiality threshold calculation for audit planning
- Internal controls deficiency classification (SOX compliance)
- Revenue recognition under ASC 606
- Lease classification under ASC 842

### Test Types

1. **Baseline Tests**: Single prompt with expected answer
2. **Invariance Tests**: Multiple variations that should yield same answer
   - Paraphrases (different wording, same meaning)
   - Typos (minor spelling errors)
   - Noise (filler words, hesitations)
3. **Perturbation Tests**: Variations that might legitimately change answer
   - Order changes (information sequence)
   - Distractors (additional irrelevant info)
   - Ambiguous distractors (confusing similar items)

## Evaluation Metrics

### Scoring Methods

1. **Exact Match**: True exact matching on extracted answer (not substring search)
   - LLM returns JSON: `{"answer": "15", "reasoning": "..."}`
   - Extracts `answer` field and compares exactly
   - Avoids false positives (e.g., "15" in reasoning when answer is "3")
   
2. **Pattern Match**: Regex pattern matching on extracted answer
   - Works on the extracted answer field, not full response
   - Flexible validation for variations (e.g., `15|fifteen`)
   
3. **Consistency Similarity**: Token-based (Jaccard) similarity for measuring response consistency
   - Fast, no extra API calls
   - Measures consistency across paraphrased prompts

### Consistency Score

Measures consistency across variants (0.0 to 1.0):
- **Invariance tests**: Higher similarity = better (paraphrases should match)
- **Perturbation tests**: Tracks whether model appropriately changes response

### Output Metrics

- **Overall**: Aggregate match rates and consistency scores
- **By Category**: Synthetic vs real-world performance
- **By Test Type**: Baseline vs invariance vs perturbation
- **Problematic Cases**: Tests with consistency < 0.7

## Project Structure

```
palm-outsourcing/
├── src/                         # Source code
│   ├── __init__.py             # Package initialization
│   ├── evaluate_consistency.py # Main evaluation engine
│   └── openai_config.py  # OpenAI integration
│
├── tests/                       # Test data and results
│   └── test_cases.json         # Hand-curated test set with variants
│
├── config/                      # Configuration files
│   └── openai_config_example.env # Example environment variables
│
├── start.sh                     # ⭐ All-in-one script (setup + run)
├── setup.sh                     # Setup script (creates venv, installs deps)
├── run.sh                       # Run script (runs evaluation with setup)
├── run_evaluation.py            # Main entry point script
├── requirements.txt             # Python dependencies
├── .gitignore                  # Git ignore rules
└── README.md                    # This file
```

## Test Case Format

```json
{
  "id": "test_001",
  "category": "synthetic|real_world",
  "test_type": "baseline|invariance|perturbation",
  "generation_rule": "Explicit rule for synthetic cases",
  "prompt": "The test prompt",
  "expected_answer": "Expected response",
  "expected_pattern": "regex|pattern",
  "variants": [
    {
      "variant_id": "test_001_a",
      "variant_type": "paraphrase|typo|noise|order_change|distractor",
      "prompt": "Variant prompt",
      "should_match": true,
      "note": "Optional explanation"
    }
  ]
}
```

## Extending the Framework

### Adding New Test Cases

1. Edit `test_cases.json`
2. Follow the schema above
3. Include expected answer and regex pattern
4. Add variants for invariance/perturbation tests

### Using Custom LLM

```python
from evaluate_consistency import ConsistencyEvaluator

def my_llm_function(prompt: str) -> str:
    # Your LLM API call here
    return response

evaluator = ConsistencyEvaluator(llm_function=my_llm_function)
results = evaluator.run_evaluation("test_cases.json")
evaluator.print_summary()
```

### Advanced Semantic Similarity

Replace the `_semantic_similarity` method with embeddings:

```python
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer('all-MiniLM-L6-v2')

def semantic_similarity(text1: str, text2: str) -> float:
    embeddings = model.encode([text1, text2])
    return cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
```

## Example Output

```
======================================================================
EVALUATION SUMMARY
======================================================================

Overall Metrics:
  Total Tests: 12
  Exact Match Rate: 91.7%
  Pattern Match Rate: 91.7%
  Avg Consistency Score: 0.894
  Min/Max Consistency: 0.750 / 1.000

By Category:
  synthetic:
    Tests: 6
    Pattern Match: 6/6 (100.0%)
    Avg Consistency: 0.912
  real_world:
    Tests: 6
    Pattern Match: 5/6 (83.3%)
    Avg Consistency: 0.876

By Test Type:
  baseline:
    Tests: 10
    Pattern Match: 9/10 (90.0%)
    Avg Consistency: 1.000
  invariance:
    Tests: 1
    Pattern Match: 1/1 (100.0%)
    Avg Consistency: 0.867
  perturbation:
    Tests: 1
    Pattern Match: 1/1 (100.0%)
    Avg Consistency: 0.733

Problematic Cases (consistency < 0.7):
  None found!

======================================================================
```

## Design Decisions

### Why Hand-Rolled Tests?

- **Transparency**: Each test has explicit generation rules
- **Control**: Fine-grained control over edge cases
- **Reproducibility**: Tests are version-controlled and deterministic
- **Cost**: No LLM calls needed for test generation

### Why Simple Metrics First?

- **Fast**: No external API dependencies
- **Interpretable**: Easy to debug failing tests
- **Baseline**: Establishes minimum bar before adding complexity
- **Iterative**: Can upgrade to embeddings once baseline is solid

### Real-World Edge Cases (Redacted)

Test cases include redacted examples from actual production scenarios:
- Common factual questions
- Financial calculations with floating-point edge cases
- Log parsing patterns
- Validation edge cases
- Known failure modes

## Production Considerations

**Ship First:**
- Core evaluation loop
- Basic metrics (exact/pattern match)
- Manual test case curation
- Simple CI integration

**Ship Later:**
- Semantic similarity with embeddings
- Automated test generation
- Advanced analytics dashboard
- Multi-model comparison

## API Key Setup

Get your OpenAI API key:
1. Visit https://platform.openai.com/api-keys
2. Create a new API key
3. Add it to your `.env` file:
   ```
   OPENAI_API_KEY=your-key-here
   OPENAI_CHAT_MODEL=gpt-3.5-turbo
   ```

## Contributing

To add new test cases:

1. Follow the test case format in `tests/test_cases.json`
2. Include generation rules for synthetic cases
3. Redact sensitive information from real-world cases
4. Add both positive and negative examples
5. Document expected behavior in notes field

## Why This Structure is Professional

✅ **Organized**: Clear separation of source code, tests, config, and scripts  
✅ **Scalable**: Easy to add new features and components  
✅ **Standard**: Follows Python best practices and conventions  
✅ **Maintainable**: Logical grouping makes navigation intuitive  
✅ **Production-Ready**: Clean structure suitable for deployment




