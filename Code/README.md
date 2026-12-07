# Code Documentation - Project Scripts

> Detailed documentation for all Python scripts in the project pipeline

---

##  Directory Structure

```
Code/
+-- README.md                          # This file
+-- phase1_collect_unit_test.py        # Phase 1: Test collection & cleaning
+-- phase2_spec_generation.py          # Phase 2: AI-assisted specification generation
+-- phase3_spec_evaluation.py          # Phase 3: Evaluation & validation
+-- .env                               # Environment variables (API keys)
+-- prompt_templates/
    +-- lean4_specification_prompt.md  # AI prompt template (721 lines)
    +-- learned_corrections.json       # Knowledge base of successful patterns
+-- Lean4/                             # Lean 4 installation (for verification)
```

---

##  Environment Setup

### 1. Create `.env` File

```bash
cd Code
# Create .env file with your API keys
echo "OPENAI_API_KEY=your_key_here" > .env
echo "GITHUB_TOKEN=your_token_here" >> .env
```

Or manually create `.env` and add:

```bash
# GitHub API Token (for repository access)
GITHUB_TOKEN=ghp_your_personal_access_token_here

# OpenAI API Key (for GPT-4 specification generation)
OPENAI_API_KEY=sk-your_openai_api_key_here
```

### 2. Install Python Dependencies

```bash
pip install pandas matplotlib seaborn openai python-dotenv requests
```

### 3. Install Lean 4 (Optional - for verification)

```bash
# Follow instructions at: https://leanprover.github.io/lean4/doc/setup.html
# Or use the bundled version in Code/Lean4/
```

---

##  Script 1: `phase1_collect_unit_test.py`

### Purpose

Collects Java unit tests from high-quality open-source repositories on GitHub, focusing on String and Integer operations.

### Features

 GitHub API integration for repository search  
 Targeted repository selection (Apache Commons, Google Guava, etc.)  
 Smart test extraction with pattern matching  
 Edge case detection (null, empty, boundary values)  
 Metadata tracking for reproducibility  
 CSV output with detailed test information  

### Usage

```bash
python Code/phase1_collect_unit_test.py
```

### Configuration Options

```python
class ImprovedUnitTestCollector:
    def search_repositories(self, 
        min_stars=100,      # Minimum GitHub stars
        max_repos=20        # Maximum repositories to process
    )
```

**Key Parameters:**

| Parameter | Default | Description |
|-----------|---------|-------------|
| `MIN_TEST_LENGTH` | 5 | Minimum lines for valid test method |
| `MIN_STRING_LENGTH` | 2 | Minimum string literal length |
| `min_stars` | 100 | Minimum repository popularity |
| `max_repos` | 20 | Maximum repositories to clone |

### Targeted Repositories

High-priority repositories with extensive String/Integer tests:

```python
targeted_repos = [
    "apache/commons-lang",      # 198+ tests
    "google/guava",             # 200+ tests
    "apache/commons-text",      # 80+ tests
    "apache/commons-io",        # 60+ tests
    "alibaba/fastjson",         # 100+ tests
    # ... 12 more repositories
]
```

### Output Files

| File | Description |
|------|-------------|
| `output_v2/collected_tests_v2.csv` | All collected tests (800 rows) |
| `output_v2/string_tests_v2.csv` | String operation tests only |
| `output_v2/integer_tests_v2.csv` | Integer operation tests only |
| `output_v2/function_*.csv` | Per-function test groups (14 files) |
| `output_v2/collection_summary_v2.md` | Human-readable statistics |
| `output_v2/collection_metadata_v2.json` | Complete metadata for reproducibility |

### CSV Schema

```csv
repository,file_path,test_name,test_code,operation_type,
function_name,assertions,string_literals,integer_literals,
is_edge_case,edge_case_type
```

**Field Descriptions:**

- **repository**: Source repository (e.g., "mockito/mockito")
- **file_path**: Relative path to test file
- **test_name**: JUnit test method name
- **test_code**: Full test method source code
- **operation_type**: "string" or "integer"
- **function_name**: Target method (e.g., "isEmpty", "addition")
- **assertions**: Extracted assertion statements
- **string_literals**: Detected string literals in test
- **integer_literals**: Detected integer values
- **is_edge_case**: True/False
- **edge_case_type**: "null", "empty", "boundary", "special", or empty

### Edge Case Detection Logic

```python
# Null checks
if 'null' in code_lower or 'isnull' in code_lower:
    edge_case_types.add('null')

# Empty checks
if '""' in test_code or "'''" in test_code or 'empty' in code_lower:
    edge_case_types.add('empty')

# Boundary values
if any(val in code_lower for val in ['max_value', 'min_value', 'maxint', 'minint']):
    edge_case_types.add('boundary')

# Special characters
if any(char in test_code for char in ['\\n', '\\t', '\\r', '\\0']):
    edge_case_types.add('special')
```

### Example Output

```csv
repository,file_path,test_name,operation_type,function_name,is_edge_case
mockito/mockito,test/StringTest.java,testEmptyString,string,isEmpty,True
commons-lang,test/IntegerTest.java,testAddition,integer,addition,False
```

### Performance

- **Processing Time**: ~5-10 minutes for 20 repositories
- **API Rate Limits**: Uses GitHub token to avoid 60 req/hour limit
- **Clone Strategy**: Shallow clone (depth=1) for speed
- **Error Handling**: Continues on clone failures, logs all errors

### Troubleshooting

**Issue: API rate limit exceeded**
```bash
# Solution: Add GitHub token to .env
GITHUB_TOKEN=ghp_your_token_here
```

**Issue: Git clone fails**
```bash
# Solution: Check network connection, repository might be private/deleted
# Script continues with remaining repositories
```

**Issue: No tests collected**
```bash
# Solution: Check min_stars and max_repos parameters
# Ensure repositories contain Java test files
```

---

## Script 2: `phase2_spec_generation.py`

### Purpose

**AI-assisted specification generation** with **iterative prompt refinement** using GPT-4 and Lean 4 compiler feedback.

### Key Innovation

This script implements a **learning loop**:

```
1. Generate Lean 4 spec from tests (GPT-4)
2. Verify with Lean 4 compiler
3. If errors → Analyze error messages
4. Refine prompt with corrections
5. Regenerate specification
6. Repeat until verified (max 5 iterations)
```

### Features

 GPT-4 integration for specification generation  
 Lean 4 compiler integration for verification  
 Automatic error analysis and prompt refinement  
 Knowledge base accumulation  
 Cost tracking ($0.0995 average per function)  
 Skip logic to avoid redundant work  

### Usage

```bash
python Code/phase2_spec_generation.py
```

### Interactive Mode

```
Found 14 function groups to process:
  1. isEmpty (147 tests)
  2. contains (146 tests)
  3. valueOf (82 tests)
  ...

Proceed with specification generation? (y/n):
```

### Configuration

```python
# API Configuration
GPT_MODEL = "gpt-4o-2024-05-13"           # AI model
INPUT_TOKEN_COST = 0.01 / 1000            # $0.01 per 1k tokens
OUTPUT_TOKEN_COST = 0.03 / 1000           # $0.03 per 1k tokens

# Generation Settings
SAMPLE_PER_GROUP = 10                      # Tests per function
MIN_TESTS_FOR_ANALYSIS = 5                 # Minimum tests required
MAX_REFINEMENT_ITERATIONS = 5              # Max retries per spec

# Paths
PROMPT_TEMPLATE_FILE = "prompt_templates/lean4_specification_prompt.md"
LEARNED_CORRECTIONS_FILE = "prompt_templates/learned_corrections.json"
```

### Prompt Template Structure

The `lean4_specification_prompt.md` template (721 lines) includes:

1. **Task Description** - What to generate
2. **Critical Requirements** - Lean 4 syntax rules
3. **Reserved Keywords** - Avoid `prefix`, `end`, `match`, etc.
4. **Comment Syntax** - `/-- documentation -/` and `--`
5. **Let Binding Rules** - Modern Lean 4 syntax (no `in` keyword)
6. **Examples** - Correct and incorrect patterns
7. **Learned Corrections** - Dynamically injected from knowledge base

### Example Prompt Refinement

**Iteration 1: Error**
```
Error: unexpected token 'prefix'; expected command
```

**Analysis:**
```python
if "unexpected token 'prefix'" in error_message:
    learned_corrections['reserved_keywords'].add('prefix')
    prompt += "\n NEVER use 'prefix' - it's RESERVED!"
```

**Iteration 2: Success** 

### Knowledge Base (`learned_corrections.json`)

```json
{
  "reserved_keywords": [
    "prefix", "end", "match", "class"
  ],
  "syntax_patterns": [
    "Use /-- -/ for documentation",
    "No 'in' keyword in let bindings",
    "Wrap all parameters in parentheses"
  ],
  "successful_patterns": [
    "namespace_used",
    "structure_used",
    "explicit_types",
    "docstrings"
  ]
}
```

### Output Files

| File | Description |
|------|-------------|
| `specifications/*_specification.lean` | Verified Lean 4 specs (14 files) |
| `specifications/phase2_summary.md` | Generation report |
| `specifications/phase2_metadata.json` | Complete metadata |
| `prompt_templates/learned_corrections.json` | Updated knowledge base |

### Example Generated Specification

```lean
/-- Formal specification for String.contains() -/

namespace StringContains

/--
Precondition: Always accepts valid String inputs
Both empty and non-empty strings are valid
-/
def contains_precondition (_s : String) (_target : String) : Prop := True

/--
Postcondition: Returns true iff target is substring of s
-/
def contains_postcondition (s : String) (target : String) (result : Bool) : Prop :=
  result = s.contains target

/-- Complete specification -/
def contains_spec (s : String) (target : String) (result : Bool) : Prop :=
  contains_precondition s target ∧ contains_postcondition s target result

end StringContains
```

### Verification Process

```bash
# Lean 4 compilation command
lake env lean --run specifications/contains_specification.lean

# Success: No output = verified 
# Failure: Error messages → analyzed and used for refinement
```

### Cost Analysis

**Per Function:**
- Input tokens: ~3,000-5,000 (prompt + tests)
- Output tokens: ~800-1,200 (specification)
- **Average cost: $0.0995**

**Total Project:**
- 14 functions × $0.0995 = **~$1.40**
- Actual (with refinements): **~$1.50**

### Performance Metrics

| Metric | Value |
|--------|-------|
| **Success Rate** | 100% (14/14 verified) |
| **Avg Iterations** | 1.0 per function |
| **Avg Generation Time** | 8-12 seconds |
| **Avg Verification Time** | 2-3 seconds |
| **Total Runtime** | ~3 minutes |

### Troubleshooting

**Issue: OpenAI API error**
```bash
# Solution: Check OPENAI_API_KEY in .env
# Ensure you have GPT-4 access
```

**Issue: Lean 4 verification fails**
```bash
# Solution: Script handles this automatically!
# Analyzes errors and refines prompt
# Retries up to MAX_REFINEMENT_ITERATIONS (5)
```

**Issue: Specifications already exist**
```bash
# Solution: Script skips existing files
# Delete specifications/*.lean to regenerate
```

---

##  Script 3: `phase3_spec_evaluation.py`

### Purpose

Comprehensive evaluation and validation of generated specifications against proposal requirements.

### Features

 Three-dimensional evaluation (Correctness, Completeness, Readability)  
 Per-function detailed metrics  
 Aggregate statistics and trends  
 Markdown report generation  
 JSON metadata for programmatic access  

### Usage

```bash
python Code/phase3_spec_evaluation.py
```

### Interactive Confirmation

```
Found 14 specifications to evaluate:
  1. addition
  2. compareTo
  3. contains
  ...

Proceed with evaluation? (y/n):
```

### Evaluation Methodology

#### 1. Correctness (Behavioral Accuracy)

**Formula:**
```python
semantic_coverage = (
    0.4 * test_assertion_alignment +
    0.3 * edge_case_coverage +
    0.3 * (1.0 if has_postcondition else 0.0)
)
```

**Metrics:**
- **Test Assertion Alignment**: How well spec matches test assertions
- **Edge Case Coverage**: Percentage of edge cases handled
- **Precondition Presence**: Does spec define valid inputs?
- **Postcondition Presence**: Does spec define expected outputs?

**Example:**
```
Function: indexOf
  - Precondition:  (defined)
  - Postcondition:  (defined)
  - Test Alignment: 0.90
  - Edge Case Coverage: 0.78 (32/41 tests)
  - Correctness Score: 0.89 
```

#### 2. Completeness (Specification Quality)

**Formula:**
```python
if has_precond and has_postcond and has_structure:
    completeness_score = 1.0  # Fully complete
elif has_precond and has_postcond:
    completeness_score = 0.7  # Partially complete
elif has_postcond:
    completeness_score = 0.5  # Minimal
else:
    completeness_score = 0.3  # Incomplete
```

**Metrics:**
- **Precondition**: Input constraints defined?
- **Postcondition**: Output guarantees defined?
- **Structure**: Proper Lean 4 organization (namespace, def, etc.)?
- **Parameter Coverage**: Number of typed parameters
- **Test Behavior Coverage**: Unique assertion patterns covered

**Example:**
```
Function: startsWith
  - Precondition: 
  - Postcondition: 
  - Structure:  (namespace + defs)
  - Parameters: 22 (well-typed)
  - Test Coverage: 41.7%
  - Completeness Score: 1.00 
```

#### 3. Readability (Developer Usability)

**Formula:**
```python
readability_score = 0.0

# Size contribution (max 0.5)
if lines_of_code < 30:
    readability_score += 0.5
elif lines_of_code < 50:
    readability_score += 0.3

# Documentation contribution (0.3)
if has_comments:
    readability_score += 0.3

# Complexity contribution (0.2)
if complexity_score < 10:
    readability_score += 0.2

readability_score = min(1.0, readability_score)
```

**Complexity Calculation:**
```python
complexity_score = 0
complexity_score += count('∧') + count('∨')  # Logical operators
complexity_score += count('∀') + count('∃')  # Quantifiers
complexity_score += count('↔')                # Bi-implications
complexity_score += 2 * (count('match') + count('cases'))  # Pattern matching

# Labels
if score >= 3: "complex"
elif score >= 1: "moderate"
else: "simple"
```

**Example:**
```
Function: length
  - LOC: 33 (concise)
  - Comments: 
  - Complexity: moderate (score: 2)
  - Readability Score: 0.80 
```

### Output Files

| File | Description |
|------|-------------|
| `evaluation/phase3_evaluation_report.md` | Comprehensive markdown report |
| `evaluation/phase3_metadata.json` | Complete evaluation metrics (JSON) |

### Report Structure

```markdown
# Phase 3 - Evaluation & Validation Report

## Summary Statistics
- Total Functions: 14
- Total Tests: 745
- Avg Correctness: 0.79/1.0
- Avg Completeness: 1.00/1.0
- Avg Readability: 0.76/1.0

## Detailed Metrics
[Tables for each dimension]

## Key Findings
- Verification success rate: 100%
- Functions with preconditions: 14/14
- Edge cases captured: 547
- Highly readable: 12/14 (86%)

## Results Summary
 All objectives achieved
```

### Success Criteria

| Criterion | Target | Achieved | Status |
|-----------|--------|----------|--------|
| Correctness | ≥ 0.70 | 0.79 |  Pass |
| Completeness | ≥ 0.70 | 1.00 |  Perfect |
| Readability | ≥ 0.70 | 0.76 |  Pass |

### Performance

- **Processing Time**: ~10 seconds for 14 specifications
- **Memory Usage**: < 50 MB
- **Output Size**: ~15 KB (report + metadata)


---

## Complete Pipeline Workflow

### Step-by-Step Execution

```bash
# 1. Setup environment
cd Code
echo "OPENAI_API_KEY=your_key_here" > .env
echo "GITHUB_TOKEN=your_token_here" >> .env

# 2. Install dependencies
pip install pandas matplotlib seaborn openai python-dotenv requests

# 3. Phase 1: Collect and clean tests
python phase1_collect_unit_test.py
# Output: output_v2/*.csv (354 cleaned tests)

# 4. Phase 2: Generate specifications
python phase2_spec_generation.py
# Confirm: y
# Output: specifications/*.lean (14 files)
# Cost: ~$1.50

# 5. Phase 3: Evaluate
python phase3_spec_evaluation.py
# Confirm: y
# Output: evaluation/phase3_evaluation_report.md
```

### Expected Timeline

| Phase | Time | Cost |
|-------|------|------|
| **Setup** | 10 min | Free |
| **Phase 1 Collection** | 8 min | Free (GitHub API) |
| **Phase 1 Cleaning** | 1 min | Free |
| **Phase 2 Generation** | 3 min | ~$1.50 (OpenAI) |
| **Phase 3 Evaluation** | 10 sec | Free |
| **Total** | ~22 min | ~$1.50 |

---

##  Dependencies

### Python Packages

```
pandas>=1.3.0           # Data manipulation
matplotlib>=3.4.0       # Visualizations
seaborn>=0.11.0         # Statistical plots
openai>=1.0.0           # GPT-4 API
python-dotenv>=0.19.0   # Environment variables
requests>=2.26.0        # HTTP requests
```

### External Tools

- **Lean 4**: Formal verification (optional, bundled in `Code/Lean4/`)
- **Git**: Repository cloning
- **Java**: For running collected tests (optional)

---

##  Common Issues

### Issue: Import errors

```bash
ModuleNotFoundError: No module named 'openai'
```

**Solution:**
```bash
pip install openai python-dotenv pandas matplotlib seaborn requests
```

### Issue: Lean 4 not found

```bash
Error: lake: command not found
```

**Solution:**
```bash
# Install system-wide
# https://leanprover.github.io/lean4/doc/setup.html
```

### Issue: GitHub rate limit

```bash
Error: API rate limit exceeded
```

**Solution:**
```bash
# Add GITHUB_TOKEN to .env
# Without token: 60 req/hour
# With token: 5000 req/hour
```

### Issue: OpenAI quota exceeded

```bash
Error: You exceeded your current quota
```

**Solution:**
```bash
# Add credits to your OpenAI account
# Or reduce SAMPLE_PER_GROUP in phase2_spec_generation.py
```

---

##  Metrics Reference

### Collection Quality

```python
{
  'total_collected': 800,
  'after_cleaning': 354,
  'retention_rate': 0.443,
  'edge_case_percentage': 0.468,
  'repositories_processed': 17
}
```

### Generation Quality

```python
{
  'specifications_generated': 14,
  'verification_success_rate': 1.00,
  'avg_iterations_per_function': 1.0,
  'total_cost_usd': 1.50,
  'avg_cost_per_function': 0.0995
}
```

### Evaluation Quality

```python
{
  'avg_correctness': 0.79,
  'avg_completeness': 1.00,
  'avg_readability': 0.76,
  'functions_passing_all_metrics': 14,
  'success_rate': 1.00
}
```

---

## Security Notes

### API Keys

- **Never commit `.env` to Git** (already in `.gitignore`)
- **Use read-only GitHub token** (no write permissions needed)
- **Monitor OpenAI usage** to avoid unexpected costs

### Data Privacy

- **All data is open-source** (public GitHub repositories)
- **No PII collected** (only unit test code)
- **Metadata anonymized** (no developer names)

---

## Further Reading

- [Lean 4 Documentation](https://leanprover.github.io/lean4/doc/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [Python Documentation](https://docs.python.org/)

---

