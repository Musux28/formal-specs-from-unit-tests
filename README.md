# Generating Formal Specifications From Unit Tests


> **Automated generation of formal specifications in Lean 4 from Java unit tests using AI-assisted analysis**

##  About This Project

Team research project developed for the **NSA INSuRE program** (Information Security Research and Education) as part of **BFOR620 – National Cybersecurity Challenges** at the **University at Albany, SUNY** (Fall 2025).

**My role:** The team worked together on every phase of the project. I contributed across the full pipeline: collecting and cleaning the Java unit-test dataset, designing and refining the GPT-4o prompts with Lean 4 compiler feedback, evaluating the generated specifications, and preparing the project report and presentations.

**Skills demonstrated:** LLM integration (OpenAI API), prompt engineering and iterative refinement, automated output evaluation, formal verification (Lean 4), Python data pipelines, GitHub API data collection.

##  Project Overview

**Objective:** Develop an AI-assisted pipeline to automatically extract formal specifications from unit tests using GPT-4 and Lean 4 theorem prover

### Key Innovation

This project introduces **iterative prompt refinement with Lean 4 compiler feedback**, enabling:
- Automatic detection and correction of specification errors
- Learning from compilation failures to improve prompt quality
- Knowledge base accumulation of successful patterns
- 100% verification success rate through intelligent iteration

---

##  Research Goals

From real-world Java unit tests, we automatically generate:

1. **Preconditions** - Rules that must hold before execution
2. **Postconditions** - Guarantees after execution
3. **Invariants** - Properties that always remain true
4. **Edge-case semantics** - Special cases like empty input, null handling

### Target Functions

- **String operations**: `isEmpty`, `contains`, `indexOf`, `lastIndexOf`, `replace`, `startsWith`, `equals`, `compareTo`, `format`, `length`, `valueOf`
- **Integer operations**: `addition`, `subtraction`, `division`, `valueOf`

---

##  Results Summary

| Metric | Target | Achieved | Status |
|--------|--------|----------|--------|
| **Unit Tests Collected** | 200-300 | 800 → 354 (cleaned) |  Exceeded |
| **Functions with Specifications** | 10+ | 14 |  Exceeded |
| **Verification Success Rate** | 70%+ | 100% |  Exceeded |
| **Avg. Correctness Score** | 0.70 | 0.79 |  Passed |
| **Avg. Completeness Score** | 0.70 | 1.00 |  Perfect |
| **Avg. Readability Score** | 0.70 | 0.76 |  Passed |

**All project objectives achieved successfully!** 

---

##  Quick Start

### Prerequisites

```bash
# Required tools
- Python 3.8+
- Lean 4 (for verification)
- Git
- OpenAI API key (GPT-4)

# Python dependencies
pip install -r requirements.txt
```

### Installation

```bash
# Clone the repository
git clone https://github.com/Musux28/formal-specs-from-unit-tests.git
cd formal-specs-from-unit-tests

# Set up environment variables
cd Code
# Create .env file with your API keys
echo "OPENAI_API_KEY=your_key_here" > .env
echo "GITHUB_TOKEN=your_token_here" >> .env
```

### Running the Pipeline

```bash
# Phase 1: Collect and clean unit tests from Java repositories
python Code/phase1_collect_unit_test.py

# Phase 2: Generate Lean 4 specifications with AI
python Code/phase2_spec_generation.py

# Phase 3: Evaluate and validate specifications
python Code/phase3_spec_evaluation.py
```

---

##  Project Structure

```
INSURE/
├-- README.md                          # Main documentation (you are here)
├-- Code/
│   ├-- README.md                      # Detailed script documentation
│   ├-- phase1_collect_unit_test.py    # Phase 1: Data collection & cleaning
│   ├-- phase2_spec_generation.py      # Phase 2: Specification generation
│   ├-- phase3_spec_evaluation.py      # Phase 3: Evaluation
│   ├-- .env                           # API keys (not in git)
│   └-- prompt_templates/
│       ├-- lean4_specification_prompt.md    # AI prompt template
│       └-- learned_corrections.json         # Knowledge base
│
├-- collected_repos/                   # Cloned Java repositories
│   ├-- assertj/
│   ├-- mockito/
│   ├-- testcontainers-java/
│   └-- [14 more repositories...]
│
├-- output_v2/                         # Phase 1 outputs
│   ├-- README.md                      # Data collection documentation
│   ├-- collected_tests_v2.csv         # All collected tests (800)
│   ├-- string_tests_v2.csv            # String operation tests (619)
│   ├-- integer_tests_v2.csv           # Integer operation tests (181)
│   ├-- function_*.csv                 # Per-function test groups (14 files)
│   ├-- collection_summary_v2.md       # Collection statistics
│   └-- collection_metadata_v2.json    # Metadata and reproducibility info
│
├-- specifications/                    # Phase 2 outputs
│   ├-- README.md                      # Specification documentation
│   ├-- *_specification.lean           # Generated Lean 4 specs (14 files)
│   ├-- phase2_summary.md              # Generation report
│   └-- phase2_metadata.json           # Generation metadata
│
├-- evaluation/                        # Phase 3 outputs
│   ├-- README.md                      # Evaluation documentation
│   ├-- phase3_evaluation_report.md    # Comprehensive evaluation
│   └-- phase3_metadata.json           # Evaluation metrics

```

---

##  Methodology

### Phase 1: Data Preparation

**Script:** `phase1_collect_unit_test.py`

1. **Collection** - Clone high-quality Java repositories (Mockito, TestNG, etc.)
2. **Extraction** - Parse `.java` test files for String/Integer operations
3. **Cleaning** - Remove invalid tests, assess quality, group by function
3. **Classification** - Identify edge cases vs. normal scenarios
4. **Cleaning** - Remove incomplete/unclear tests
5. **Grouping** - Organize by function (e.g., all `String.isEmpty` tests together)

**Output:** 354 clean, well-documented unit tests across 14 functions

See: [`output_v2/README.md`](output_v2/README.md)

### Phase 2: Specification Inference (AI-Assisted)

**Script:** `phase2_spec_generation.py`

1. **Prompt Engineering** - Load curated Lean 4 generation prompt
2. **AI Generation** - GPT-4 analyzes tests → generates Lean 4 specifications
3. **Verification** - Compile with Lean 4 compiler
4. **Error Analysis** - Parse compilation errors (e.g., syntax issues, reserved keywords)
5. **Prompt Refinement** - Update prompt with corrections
6. **Iteration** - Repeat until verified (max 5 iterations)
7. **Knowledge Accumulation** - Save successful patterns for future use

**Innovation:** Real-time learning loop that fixes its own mistakes!

**Output:** 14 verified Lean 4 specifications (100% success rate)

See: [`specifications/README.md`](specifications/README.md)

### Phase 3: Refinement and Validation

**Script:** `phase3_spec_evaluation.py`

1. **Correctness** - Do specs match intended behaviors?
   - Test assertion alignment
   - Edge case coverage
   - Pre/postcondition presence

2. **Completeness** - Are they neither over- nor under-specified?
   - Structural completeness
   - Test behavior coverage
   - Parameter coverage

3. **Readability** - Can developers understand and trust them?
   - Lines of code
   - Comment presence
   - Complexity analysis

**Output:** Comprehensive evaluation report with quality metrics

See: [`evaluation/README.md`](evaluation/README.md)

---

##  Key Findings

###  Successes

1. **High Verification Rate**: 100% of generated specifications compile successfully
2. **Complete Specifications**: All 14 functions have preconditions + postconditions + structure
3. **Strong Correctness**: Average semantic coverage of 0.79/1.0
4. **Excellent Readability**: 86% of specs scored > 0.7 in readability
5. **Edge Case Handling**: Captured 547 edge cases across all functions
6. **Cost Efficiency**: Average $0.0995 per specification

###  Insights

1. **Iterative Refinement Works**: Average 1.0 iterations per function shows prompt quality
2. **Knowledge Base Valuable**: Learned corrections prevent recurring errors
3. **Complex Functions Harder**: `indexOf`, `lastIndexOf` had lower readability (longer specs)
4. **Edge Cases Critical**: Functions with more edge cases → better specifications

###  Challenges

1. **Lean 4 Reserved Keywords**: Required prompt updates to avoid `prefix`, `end`, etc.
2. **Comment Syntax**: Lean 4's `/-- -/` syntax needs explicit documentation
3. **Let Binding Syntax**: Modern Lean 4 removed `in` keyword (common error)
4. **Manual Review Still Needed**: Specs are verified, but semantic accuracy needs human check

---

##  Documentation

| Document | Description |
|----------|-------------|
| [Code/README.md](Code/README.md) | Detailed script documentation with usage examples |
| [output_v2/README.md](output_v2/README.md) | Data collection process and statistics |
| [specifications/README.md](specifications/README.md) | Specification generation methodology |
| [evaluation/README.md](evaluation/README.md) | Evaluation metrics and methodology |

---

## 🔧 Configuration

### Environment Variables (`.env`)

```bash
# GitHub API (for repository access)
GITHUB_TOKEN=ghp_your_token_here

# OpenAI API (for GPT-4 specification generation)
OPENAI_API_KEY=sk-your_key_here
```

### Customization Options

**`phase1_collect_unit_test.py`:**
```python
min_stars=100          # Minimum GitHub stars for repositories
max_repos=20           # Maximum repositories to process
MIN_TEST_LENGTH=5      # Minimum test method length (lines)
```

**`phase2_spec_generation.py`:**
```python
GPT_MODEL = "gpt-4o-2024-05-13"          # AI model to use
SAMPLE_PER_GROUP = 10                    # Tests per function
MAX_REFINEMENT_ITERATIONS = 5            # Max retries per spec
```

**`phase3_spec_evaluation.py`:**
```python
# Metric weightings (customizable)
semantic_coverage = 0.4 * test_alignment + 0.3 * edge_coverage + 0.3 * postcond
```

---

##  Sample Output

### Generated Lean 4 Specification

```lean
/-- Formal specification for String.isEmpty() operation -/

namespace StringIsEmpty

/--
Precondition: Always accepts valid String inputs
Empty string, whitespace, and normal strings are all valid inputs
-/
def isEmpty_precondition (_s : String) : Prop := True

/--
Postcondition: Returns true if and only if string length is zero
-/
def isEmpty_postcondition (s : String) (result : Bool) : Prop :=
  result = (s.length = 0)

/-- Complete specification combining precondition and postcondition -/
def isEmpty_spec (s : String) (result : Bool) : Prop :=
  isEmpty_precondition s ∧ isEmpty_postcondition s result

end StringIsEmpty
```

### Evaluation Metrics

```
Function: isEmpty
  Correctness: 0.62/1.0
    - Test Alignment: 0.85
    - Edge Case Coverage: 1.00 (147/147 tests are edge cases!)
  Completeness: 1.00/1.0 
  Readability: 0.80/1.0
    - LOC: 38 (concise)
    - Comments: 
    - Complexity: complex (but manageable)
```

---

##  Contributing

This is an open-source research project. Contributions and feedback are welcome!

Feel free to:
- Open issues for bugs or suggestions
- Submit pull requests for improvements
- Use and adapt the code for your own projects

---

##  License

This project follows academic research guidelines and is available for educational and research purposes.

---

##  Acknowledgments

- **Lean 4 Community** - Formal methods framework
- **OpenAI** - GPT-4 API for specification generation
- **Open Source Community** - Java test repositories (Mockito, TestNG, etc.)
- **GitHub** - Platform for collaboration and hosting

---

##  Key Technologies

- [Lean 4 Theorem Prover](https://leanprover.github.io/) - Formal verification
- [OpenAI GPT-4](https://openai.com/gpt-4) - AI-assisted specification generation
- [Java](https://www.java.com/) - Source language for unit tests
- [Python](https://www.python.org/) - Pipeline implementation
- Java Unit Testing Frameworks (JUnit, TestNG, Mockito)

---

##  Quick Links

- [Phase 1: Data Collection](output_v2/README.md)
- [Phase 2: Specification Generation](specifications/README.md)
- [Phase 3: Evaluation & Validation](evaluation/README.md)
- [Script Documentation](Code/README.md)

---

