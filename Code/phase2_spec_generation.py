"""
Phase 2: Formal Specification Generation with Iterative Prompt Refinement
Generate Lean 4 specifications from collected Java unit tests

INNOVATION: Real-time prompt refinement based on Lean 4 compilation feedback
- Analyzes compilation errors to identify prompt issues
- Refines prompt with learned patterns
- Maintains knowledge base of successful patterns
- Achieves verified specifications through iterative improvement

Phase: 2 - Pattern Analysis and Specification Generation
"""

import os
import re
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dotenv import load_dotenv
import csv
from collections import defaultdict

try:
    import openai
except ImportError:
    openai = None

# Project-relative paths (following Phase 1 structure)
PROJECT_ROOT = Path(__file__).parent.parent
CODE_DIR = PROJECT_ROOT / "Code"
INPUT_DIR = PROJECT_ROOT / "output_v2"  # Phase 1 output
OUTPUT_DIR = PROJECT_ROOT / "specifications"  # Phase 2 output
ENV_FILE = CODE_DIR / ".env"

# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)

# Create output directory
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Configuration
MIN_TESTS_FOR_ANALYSIS = 5
SAMPLE_PER_GROUP = 10
MAX_REFINEMENT_ITERATIONS = 5  # Maximum prompt refinement attempts
GPT_MODEL = "gpt-4o-2024-05-13"
INPUT_TOKEN_COST = 0.01 / 1000
OUTPUT_TOKEN_COST = 0.03 / 1000

# Metadata tracking
metadata = {
    'project': 'Generating Formal Specifications From Unit Tests',
    'phase': 'Phase 2 - Specification Generation with Prompt Refinement',
    'timestamp': datetime.now().isoformat(),
    'input_directory': str(INPUT_DIR),
    'output_directory': str(OUTPUT_DIR),
    'configuration': {
        'gpt_model': GPT_MODEL,
        'sample_per_group': SAMPLE_PER_GROUP,
        'min_tests_for_analysis': MIN_TESTS_FOR_ANALYSIS,
        'max_refinement_iterations': MAX_REFINEMENT_ITERATIONS
    },
    'specifications_generated': [],
    'verification_results': [],
    'prompt_refinements': [],
    'learned_patterns': {
        'successful_patterns': [],
        'problematic_patterns': []
    },
    'total_cost': 0.0,
    'errors_encountered': []
}

PROMPT_TEMPLATE_FILE = CODE_DIR / "prompt_templates" / "lean4_specification_prompt.md"
LEARNED_CORRECTIONS_FILE = CODE_DIR / "prompt_templates" / "learned_corrections.json"

class PromptTemplateManager:
    """
    Manages persistent prompt template with learned corrections
    Following reproducibility standards
    """
    
    def __init__(self):
        self.template_file = PROMPT_TEMPLATE_FILE
        self.corrections_file = LEARNED_CORRECTIONS_FILE
        self.template_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.learned_corrections = self._load_corrections()
        self.template_content = self._load_template()
    
    def _load_template(self) -> str:
        if not self.template_file.exists():
            print(f" Prompt template not found at {self.template_file}")
            print(f"  Using default embedded template")
            return self._get_default_template()
        
        with open(self.template_file, 'r', encoding='utf-8') as f:
            return f.read()
    
    def _load_corrections(self) -> List[Dict[str, Any]]:
        if not self.corrections_file.exists():
            return []
        
        try:
            with open(self.corrections_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f" Error loading corrections: {e}")
            return []
    
    def _save_corrections(self):
        with open(self.corrections_file, 'w', encoding='utf-8') as f:
            json.dump(self.learned_corrections, f, indent=2, ensure_ascii=False)
    
    def _get_default_template(self) -> str:
        return """# Lean 4 Specification Generation Prompt Template
# Default template - create full template at: {template_file}
{learned_corrections}
{test_data}
"""
    
    def add_correction(self, error_type: str, correction: str, 
                      problematic_code: List[str], function_context: str = ""):
        correction_entry = {
            'error_type': error_type,
            'correction': correction,
            'problematic_code': problematic_code,
            'function_context': function_context,
            'timestamp': datetime.now().isoformat(),
            'occurrences': 1
        }
        
        existing = None
        for idx, corr in enumerate(self.learned_corrections):
            if corr['error_type'] == error_type and corr['correction'][:50] == correction[:50]:
                existing = idx
                break
        
        if existing is not None:
            self.learned_corrections[existing]['occurrences'] += 1
            self.learned_corrections[existing]['timestamp'] = datetime.now().isoformat()
            print(f"  📚 Updated existing correction (now {self.learned_corrections[existing]['occurrences']} occurrences)")
        else:
            self.learned_corrections.append(correction_entry)
            print(f"  📚 Added new correction to knowledge base")
        
        self._save_corrections()
        self._update_template()
    
    def _update_template(self):
        if not self.template_file.exists():
            print(f"   Template file doesn't exist, skipping update")
            return
        
        corrections_md = self._format_corrections_as_markdown()
        
        with open(self.template_file, 'r', encoding='utf-8') as f:
            template = f.read()
        
        if '{learned_corrections}' in template:
            updated_template = template.replace('{learned_corrections}', corrections_md)
        else:
            marker = "## LEARNED CORRECTIONS (Auto-Updated)"
            end_marker = "## END LEARNED CORRECTIONS"
            
            if marker in template and end_marker in template:
                start_idx = template.index(marker)
                end_idx = template.index(end_marker) + len(end_marker)
                
                updated_template = (
                    template[:start_idx] + 
                    marker + "\n" + corrections_md + "\n" + end_marker +
                    template[end_idx:]
                )
            else:
                updated_template = template + "\n\n" + marker + "\n" + corrections_md + "\n" + end_marker
        
        updated_template = updated_template.replace(
            '{timestamp}', 
            datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )
        
        with open(self.template_file, 'w', encoding='utf-8') as f:
            f.write(updated_template)
        
        print(f"   Template updated with {len(self.learned_corrections)} learned corrections")
    
    def _format_corrections_as_markdown(self) -> str:
        if not self.learned_corrections:
            return "<!-- No corrections learned yet -->"
        
        sorted_corrections = sorted(
            self.learned_corrections, 
            key=lambda x: x['occurrences'], 
            reverse=True
        )
        
        md = f"<!-- Auto-generated on {datetime.now().isoformat()} -->\n"
        md += f"<!-- Total corrections: {len(self.learned_corrections)} -->\n\n"
        
        for idx, corr in enumerate(sorted_corrections, 1):
            md += f"### Learned Correction #{idx} ({corr['occurrences']} occurrences)\n"
            md += f"**Error Type**: `{corr['error_type']}`\n\n"
            md += f"**Correction**:\n{corr['correction']}\n\n"
            
            if corr.get('problematic_code'):
                md += f"**Problematic Code Examples**:\n"
                for code in corr['problematic_code'][:3]:
                    md += f"- `{code}`\n"
                md += "\n"
            
            if corr.get('function_context'):
                md += f"**Context**: {corr['function_context']}\n\n"
            
            md += f"*Last seen*: {corr['timestamp']}\n\n"
            md += "---\n\n"
        
        return md
    
    def build_prompt(self, function_name: str, test_rows: List[Dict[str, str]]) -> str:
        test_data_md = ""
        for i, row in enumerate(test_rows, 1):
            test_data_md += f"\n--- Test Case {i} ---\n"
            test_data_md += f"Method: {row.get('method_name', 'unknown')}\n"
            test_data_md += f"Function Tested: {row.get('function_tested', 'unknown')}\n"
            
            method_body = row.get('method_body', '')
            if len(method_body) > 500:
                method_body = method_body[:500] + "...[truncated]"
            test_data_md += f"Test Body:\n{method_body}\n"
            
            assertions = row.get('assertions', '')
            if assertions:
                test_data_md += f"Assertions: {assertions}\n"
            
            string_literals = row.get('string_literals', '')
            if string_literals:
                test_data_md += f"String Literals: {string_literals}\n"
            
            integer_literals = row.get('integer_literals', '')
            if integer_literals:
                test_data_md += f"Integer Literals: {integer_literals}\n"
            
            is_edge = row.get('is_edge_case', 'False')
            if is_edge.lower() == 'true':
                test_data_md += " This is an EDGE CASE test\n"
        
        corrections_md = self._format_corrections_as_markdown()
        
        prompt = self.template_content
        prompt = prompt.replace('{function_name}', function_name)
        prompt = prompt.replace('{test_data}', test_data_md)
        prompt = prompt.replace('{learned_corrections}', corrections_md)
        prompt = prompt.replace('{timestamp}', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
        return prompt

prompt_manager = PromptTemplateManager()

class PromptRefinementEngine:
    """
    Intelligent prompt refinement system that learns from Lean 4 compilation errors
    Following reproducibility standards
    """
    
    def __init__(self):
        self.knowledge_base = {
            'common_errors': defaultdict(list),  # error_type -> [solutions]
            'successful_patterns': [],
            'problematic_constructs': set(),
            'working_constructs': set()
        }
        self.refinement_history = []
    
    def analyze_compilation_error(self, error_output: str) -> Dict[str, Any]:
        """
        Analyze Lean 4 compilation error to identify root cause
        Returns structured error analysis for prompt refinement
        
        NOW HANDLES: Both compilation errors AND linter warnings
        """
        analysis = {
            'error_type': 'unknown',
            'problematic_code': [],
            'suggested_fixes': [],
            'prompt_adjustments': [],
            'full_error': error_output,
            'is_warning': False  # NEW: Track if this is a warning vs error
        }
        
        # Common Lean 4 error patterns
        error_patterns = {
            'undefined_name': {
                'pattern': r"unknown identifier '([^']+)'",
                'category': 'undefined_name',
                'fix': 'Define missing identifier or use correct Lean 4 stdlib'
            },
            'type_mismatch': {
                'pattern': r"type mismatch|expected type|has type|Application type mismatch",
                'category': 'type_mismatch',
                'fix': 'Fix type annotations and ensure type compatibility'
            },
            'syntax_error': {
                'pattern': r"expected|unexpected token|invalid syntax",
                'category': 'syntax_error',
                'fix': 'Correct Lean 4 syntax'
            },
            'missing_definition': {
                'pattern': r"unknown constant|unknown function",
                'category': 'missing_definition',
                'fix': 'Provide complete implementation'
            },
            'incomplete_pattern': {
                'pattern': r"missing cases|incomplete match",
                'category': 'incomplete_pattern',
                'fix': 'Add all pattern matching cases'
            },
            # ENHANCED: Unused variable detection (warnings)
            'unused_variable': {
                'pattern': r"unused (variable|argument) `([^`]+)`",
                'category': 'unused_variable',
                'fix': 'Remove unused variable or prefix with underscore'
            }
        }
        
        # Analyze error/warning
        for error_name, error_info in error_patterns.items():
            if re.search(error_info['pattern'], error_output, re.IGNORECASE):
                analysis['error_type'] = error_info['category']
                analysis['suggested_fixes'].append(error_info['fix'])
                
                # Check if this is a linter warning (not a compilation error)
                if error_name == 'unused_variable' and 'Note: This linter can be disabled' in error_output:
                    analysis['is_warning'] = True
                
                # Extract specific problematic code
                matches = re.findall(error_info['pattern'], error_output, re.IGNORECASE)
                analysis['problematic_code'].extend(matches)
        
        # Extract specific argument names from type mismatch errors
        if analysis['error_type'] == 'type_mismatch':
            arg_match = re.search(r'The argument\s+(\w+)\s+has type', error_output)
            if arg_match:
                analysis['problematic_code'].append(f"argument: {arg_match.group(1)}")
            
            expected_type_match = re.search(r'expected to have type\s+([\w\.]+)', error_output)
            if expected_type_match:
                analysis['problematic_code'].append(f"expected_type: {expected_type_match.group(1)}")
            
            actual_type_match = re.search(r'has type\s+([\w\.]+)', error_output)
            if actual_type_match:
                analysis['problematic_code'].append(f"actual_type: {actual_type_match.group(1)}")
        
        # ENHANCED: Extract unused variable/argument names
        elif analysis['error_type'] == 'unused_variable':
            # Pattern: "unused variable `varname`" or "unused argument `varname`"
            unused_matches = re.findall(r"unused (?:variable|argument) `([^`]+)`", error_output)
            if unused_matches:
                # Handle both string and tuple results from regex
                for match in unused_matches:
                    var_name = match if isinstance(match, str) else (match[0] if match else "")
                    if var_name:
                        analysis['problematic_code'].append(f"unused_var: {var_name}")
                print(f"  DEBUG: Detected unused variables: {[m if isinstance(m, str) else m[0] for m in unused_matches]}")
        
        # Generate prompt adjustments
        analysis['prompt_adjustments'] = self._generate_prompt_adjustments(analysis)
        
        # Track in knowledge base
        self.knowledge_base['common_errors'][analysis['error_type']].append({
            'error': error_output[:200],
            'fixes': analysis['suggested_fixes'],
            'is_warning': analysis['is_warning'],
            'timestamp': datetime.now().isoformat()
        })
        
        return analysis
    
    def _generate_prompt_adjustments(self, error_analysis: Dict[str, Any]) -> List[str]:
        """
        Generate specific prompt adjustments based on error analysis
        """
        adjustments = []
        
        error_type = error_analysis['error_type']
        error_output = error_analysis.get('full_error', '')
        
        if error_type == 'undefined_name':
            adjustments.append(
                "CRITICAL: Only use identifiers from Lean 4 standard library. "
                "Common undefined names: ensure String functions use correct syntax "
                "(e.g., String.length, String.isEmpty, not s.length())"
            )
            adjustments.append(
                "If you need custom functions, define them explicitly with full implementation"
            )
        
        elif error_type == 'type_mismatch':
            adjustments.append(
                "CRITICAL: Ensure all type annotations are explicit and correct. "
                "Common issues: Int vs Nat, String indexing returns Char not String"
            )
            
            # String.extract type mismatch
            if 'String.extract' in error_output and 'String.Pos' in error_output:
                adjustments.append(
                    "CRITICAL STRING.EXTRACT ERROR: "
                    "String.extract requires String.Pos arguments, NOT Nat or Int!\n"
                    "CORRECT USAGE:\n"
                    "  - String.extract (s : String) (start : String.Pos) (stop : String.Pos) : String\n"
                    "  - To convert Nat to String.Pos: use ⟨n⟩ syntax (angle brackets)\n"
                    "  - Example: s.extract ⟨0⟩ ⟨5⟩  (NOT s.extract 0 5)\n"
                    "COMMON PATTERNS:\n"
                    "  - Substring from index i to j: s.extract ⟨i⟩ ⟨j⟩\n"
                    "  - First n characters: s.extract ⟨0⟩ ⟨n⟩\n"
                    "  - From index i to end: s.extract ⟨i⟩ ⟨s.length⟩\n"
                    "NEVER use: s.extract i j (where i, j are Nat)"
                )
            
            # String.get type mismatch
            elif 'String.get' in error_output or 'has type Nat' in error_output:
                adjustments.append(
                    "CRITICAL STRING INDEXING ERROR: "
                    "String.get requires String.Pos argument, NOT Nat!\n"
                    "CORRECT USAGE:\n"
                    "  - String.get (s : String) (pos : String.Pos) : Char\n"
                    "  - To convert Nat to String.Pos: use ⟨n⟩ syntax\n"
                    "  - Example: s.get ⟨i⟩  (NOT s.get i)\n"
                    "ALTERNATIVE: Use String operations that accept Nat directly:\n"
                    "  - s[i] syntax (array-style) if available\n"
                    "  - Or define helper: def getAt (s : String) (n : Nat) : Char := s.get ⟨n⟩"
                )
            
            else:
                adjustments.append(
                    "Use type coercions when needed (e.g., Int.ofNat for Nat → Int)"
                )
        
        elif error_type == 'syntax_error':
            adjustments.append(
                "CRITICAL: Review Lean 4 syntax carefully. "
                "Common issues: missing colons before types, wrong arrow syntax (→ not ->), "
                "incorrect structure syntax"
            )
        
        elif error_type == 'missing_definition':
            adjustments.append(
                "CRITICAL: Provide complete implementations. Do NOT use 'sorry', 'admit', "
                "or leave functions undefined"
            )
        
        elif error_type == 'incomplete_pattern':
            adjustments.append(
                "CRITICAL: Ensure all pattern matching cases are covered. "
                "Use wildcard patterns (_) for remaining cases if needed"
            )
        
        # FIXED: Unused variable handling with proper tuple handling
        elif error_type == 'unused_variable':
            # Extract unused variable names from problematic_code
            # problematic_code contains strings like "unused_var: varname"
            unused_vars = []
            for item in error_analysis['problematic_code']:
                # Handle both string and tuple cases
                if isinstance(item, tuple):
                    # If it's a tuple, join elements or take first element
                    item_str = item[0] if item else ""
                else:
                    item_str = str(item)
                
                # Extract variable name from "unused_var: varname" format
                if item_str.startswith('unused_var:'):
                    var_name = item_str.replace('unused_var:', '').strip()
                    unused_vars.append(var_name)
            
            # If no variables extracted, try direct regex on error output
            if not unused_vars:
                matches = re.findall(r"unused (?:variable|argument) `([^`]+)`", error_output)
                unused_vars = [m if isinstance(m, str) else m[0] for m in matches]
            
            adjustments.append(
                "🚨 CRITICAL LINTER WARNING - UNUSED VARIABLES DETECTED 🚨\n"
                "This is a LINTER WARNING that prevents clean compilation.\n"
                f"Unused variables/arguments detected: {', '.join(unused_vars) if unused_vars else 'see error output'}\n\n"
                "MANDATORY FIX FOR FORMAL SPECIFICATIONS:\n\n"
                " PREFERRED SOLUTION: PREFIX with underscore (keeps semantic information)\n"
                "    BEFORE: def indexOf_precondition (s : String) (c : Char) : Prop := True\n"
                "    AFTER:  def indexOf_precondition (_s : String) (_c : Char) : Prop := True\n"
                "   WHY: Maintains function signature documentation while silencing warning\n\n"
                " ONLY IF TRULY IRRELEVANT: Remove the variable entirely\n"
                "   Use this ONLY when parameter has no semantic meaning\n"
                "    BEFORE: def helper (s : String) (unused : Int) : Bool := s.isEmpty\n"
                "    AFTER:  def helper (s : String) : Bool := s.isEmpty\n\n"
                " FOR PRECONDITIONS SPECIFICALLY:\n"
                "   - Preconditions should document ALL function inputs\n"
                "   - Even if current condition is 'True' (no restrictions)\n"
                "   - Use underscore prefix for unused parameters\n"
                "   - Example: def func_precondition (_param1 : T1) (_param2 : T2) : Prop := True\n\n"
                "BEST PRACTICE FOR FORMAL SPECIFICATIONS:\n"
                "- Preconditions, postconditions, and specification structures should have MATCHING signatures\n"
                "- This maintains compositionality and traceability to original function\n"
                "- Underscore prefix is the standard Lean 4 idiom for intentionally unused parameters\n\n"
                "STANDARD: Keep specifications complete and semantically meaningful.\n"
                "Prefer underscore prefix over parameter removal for documentation clarity."
            )
            
            if unused_vars:
                adjustments.append(
                    f"SPECIFIC FIX FOR DETECTED ISSUES:\n"
                    f"Variables to fix: {', '.join(unused_vars)}\n"
                    "For preconditions/postconditions: Prefix each with underscore (e.g., _s, _c)\n"
                    "For helper functions: Remove if truly irrelevant, otherwise prefix with underscore"
                )
        
        else:
            adjustments.append(
                "CRITICAL: Ensure code is complete, syntactically correct, and uses only "
                "Lean 4 standard library"
            )
        
        return adjustments
    
    def refine_prompt(self, original_prompt: str, error_analysis: Dict[str, Any], 
                     iteration: int, function_name: str = "") -> str:
        refinement_info = {
            'iteration': iteration,
            'error_type': error_analysis['error_type'],
            'timestamp': datetime.now().isoformat(),
            'adjustments_applied': error_analysis['prompt_adjustments']
        }
        
        for adjustment in error_analysis['prompt_adjustments']:
            prompt_manager.add_correction(
                error_type=error_analysis['error_type'],
                correction=adjustment,
                problematic_code=error_analysis['problematic_code'],
                function_context=function_name
            )
        
        refinement_section = f"""

 PROMPT REFINEMENT - ITERATION {iteration} 
Previous attempt failed with error type: {error_analysis['error_type']}

REQUIRED CORRECTIONS (CRITICAL):
"""
        
        for i, adjustment in enumerate(error_analysis['prompt_adjustments'], 1):
            refinement_section += f"{i}. {adjustment}\n"
        
        if error_analysis['problematic_code']:
            refinement_section += f"\nPROBLEMATIC CONSTRUCTS FROM PREVIOUS ATTEMPT:\n"
            for code in error_analysis['problematic_code'][:3]:
                refinement_section += f"  - {code}\n"
        
        if self.knowledge_base['working_constructs']:
            refinement_section += f"\nSUCCESSFUL PATTERNS TO FOLLOW:\n"
            for pattern in list(self.knowledge_base['working_constructs'])[:3]:
                refinement_section += f"  ✓ {pattern}\n"
        
        refinement_section += """
VERIFICATION REQUIREMENT:
The generated code MUST compile successfully with Lean 4 compiler.
Focus on correctness over completeness.
Use simple, verified patterns rather than complex unverified ones.

"""
        
        if "REQUIREMENTS:" in original_prompt:
            parts = original_prompt.split("REQUIREMENTS:", 1)
            refined_prompt = parts[0] + "REQUIREMENTS:" + parts[1].split("UNIT TEST DATA:", 1)[0]
            refined_prompt += refinement_section
            refined_prompt += "UNIT TEST DATA:" + parts[1].split("UNIT TEST DATA:", 1)[1]
        else:
            refined_prompt = refinement_section + "\n" + original_prompt
        
        self.refinement_history.append(refinement_info)
        metadata['prompt_refinements'].append(refinement_info)
        
        return refined_prompt
    
    def record_success(self, lean_code: str):
        """
        Record successful patterns from verified code
        """
        # Extract patterns from successful code
        patterns = {
            'namespace_used': bool(re.search(r'namespace \w+', lean_code)),
            'structure_used': bool(re.search(r'structure \w+', lean_code)),
            'def_used': bool(re.search(r'def \w+', lean_code)),
            'explicit_types': bool(re.search(r':\s*(String|Int|Nat|Bool)', lean_code)),
            'docstrings': bool(re.search(r'/--', lean_code))
        }
        
        for pattern, present in patterns.items():
            if present:
                self.knowledge_base['working_constructs'].add(pattern)
        
        # Store successful code snippet (first 100 chars)
        self.knowledge_base['successful_patterns'].append({
            'code_snippet': lean_code[:100],
            'patterns': [k for k, v in patterns.items() if v],
            'timestamp': datetime.now().isoformat()
        })
        
        metadata['learned_patterns']['successful_patterns'].append({
            'patterns': [k for k, v in patterns.items() if v],
            'timestamp': datetime.now().isoformat()
        })

# Initialize global refinement engine
refinement_engine = PromptRefinementEngine()

def get_openai_api_key() -> Optional[str]:
    """Get OpenAI API key from environment"""
    return os.environ.get("OPENAI_API_KEY")

def check_lean4_installed() -> bool:
    """Check if Lean 4 compiler is installed and accessible"""
    try:
        result = subprocess.run(
            ['lean', '--version'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            version = result.stdout.strip()
            print(f" Lean 4 compiler found: {version}")
            return True
        else:
            return False
    except FileNotFoundError:
        print(" Lean 4 compiler not found in PATH")
        print("  Continuing without verification (generation only mode)")
        return False
    except Exception as e:
        print(f" Error checking Lean 4: {e}")
        return False

def load_function_tests(function_name: str) -> Optional[List[Dict[str, str]]]:
    """Load tests for a specific function from Phase 1 output"""
    safe_name = function_name.replace(".", "_")
    function_file = INPUT_DIR / f"function_{safe_name}_tests.csv"
    
    if function_file.exists():
        try:
            tests = []
            with open(function_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    tests.append(row)
            print(f"  Loaded {len(tests)} tests from {function_file.name}")
            return tests
        except Exception as e:
            error_msg = f"Error loading {function_file}: {e}"
            print(f"   {error_msg}")
            metadata['errors_encountered'].append({
                'timestamp': datetime.now().isoformat(),
                'function': function_name,
                'error': error_msg,
                'stage': 'load_tests'
            })
            return None
    else:
        print(f"   File not found: {function_file.name}")
        return None

def build_specification_prompt(function_name: str, test_rows: List[Dict[str, str]]) -> str:
    return prompt_manager.build_prompt(function_name, test_rows)

def call_gpt4(prompt: str, model: str = GPT_MODEL, max_tokens: int = 1024, 
              temperature: float = 0.0) -> Tuple[str, Dict[str, int]]:
    """Call GPT-4 API with error handling and usage tracking"""
    if openai is None:
        raise ImportError("openai package not installed. Run: pip install openai")
    
    api_key = get_openai_api_key()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not found. Check .env file.")
    
    try:
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        
        usage = {
            "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
            "completion_tokens": response.usage.completion_tokens if response.usage else 0
        }
        
        content = response.choices[0].message.content
        return content, usage
    
    except Exception as e:
        error_msg = f"GPT-4 API call failed: {e}"
        print(f"  ✗ {error_msg}")
        metadata['errors_encountered'].append({
            'timestamp': datetime.now().isoformat(),
            'error': error_msg,
            'stage': 'gpt4_call'
        })
        raise

def clean_lean_output(lean_code: str) -> str:
    """Remove markdown code blocks and ensure clean Lean 4 code"""
    lines = lean_code.splitlines()
    cleaned = []
    in_code_block = False
    
    for line in lines:
        stripped = line.strip()
        
        if stripped.startswith("```lean") or stripped.startswith("```"):
            in_code_block = not in_code_block
            continue
        
        if not in_code_block and not any(stripped.startswith(kw) for kw in 
            ['namespace', 'def', 'structure', 'theorem', 'lemma', '--', 'import', '/']):
            continue
        
        cleaned.append(line)
    
    return "\n".join(cleaned).strip()

def verify_lean4_code(lean_file: Path) -> Tuple[bool, str]:
    """
    Verify Lean 4 code using lean compiler
    Returns: (success: bool, output: str)
    
    Following standards: Treat linter warnings as failures
    to ensure production-quality, clean specifications.
    """
    try:
        print(f"  Verifying with Lean 4 compiler...")
        result = subprocess.run(
            ['lean', str(lean_file)],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Combine stdout and stderr for comprehensive checking
        full_output = result.stdout + "\n" + result.stderr
        
        # Check for compilation errors (returncode != 0)
        if result.returncode != 0:
            print(f"  ✗ Compilation failed (errors present)")
            error_output = result.stderr if result.stderr else result.stdout
            print(f"  Error: {error_output[:200]}...")
            return False, error_output
        
        # NEW: Check for linter warnings even if compilation succeeded
        # Following standards for production-quality code
        warning_patterns = [
            r"unused variable `[^`]+`",
            r"unused argument `[^`]+`",
            r"Note: This linter can be disabled",
            r"warning:",
            r"linter\."
        ]
        
        has_warnings = any(re.search(pattern, full_output, re.IGNORECASE) 
                          for pattern in warning_patterns)
        
        if has_warnings:
            print(f"   Compilation succeeded but WARNINGS present")
            print(f"  Warning: {full_output[:200]}...")
            # Treat warnings as failures for refinement
            return False, full_output
        
        # Clean compilation: no errors, no warnings
        print(f"   Compilation successful (no warnings)")
        return True, full_output
    
    except subprocess.TimeoutExpired:
        error_msg = "Lean 4 compilation timed out (>30s)"
        print(f"   {error_msg}")
        return False, error_msg
    
    except Exception as e:
        error_msg = f"Verification error: {e}"
        print(f"   {error_msg}")
        return False, error_msg

def estimate_cost(usage: Dict[str, int]) -> float:
    """Calculate estimated API cost"""
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)
    return (input_tokens * INPUT_TOKEN_COST) + (output_tokens * OUTPUT_TOKEN_COST)

def check_specification_exists(function_name: str) -> bool:
    """
    Check if specification already exists for function
    Following reproducibility standards
    """
    safe_name = function_name.replace(".", "_")
    lean_file = OUTPUT_DIR / f"{safe_name}_specification.lean"
    
    if lean_file.exists():
        print(f"  Specification already exists: {lean_file.name}")
        return True
    return False

def generate_specification_with_refinement(function_name: str, tests: List[Dict[str, str]], 
                                          verify_enabled: bool = True, 
                                          skip_if_exists: bool = True) -> Dict[str, Any]:
    """
    Generate and verify Lean 4 specification with iterative prompt refinement
    KEY INNOVATION: Refines prompt based on verification failures
    
    NEW: Skip generation if specification already exists
    """
    result = {
        'function': function_name,
        'timestamp': datetime.now().isoformat(),
        'tests_used': len(tests),
        'success': False,
        'iterations': 0,
        'total_cost': 0.0,
        'specification_file': None,
        'refinement_history': [],
        'errors': [],
        'skipped': False
    }
    
    print(f"\n{'='*70}")
    print(f"Generating specification: {function_name}")
    print(f"{'='*70}")
    
    # NEW: Check if specification exists
    if skip_if_exists and check_specification_exists(function_name):
        print(f"  SKIPPED - Specification already exists")
        result['skipped'] = True
        result['success'] = None
        safe_name = function_name.replace(".", "_")
        result['specification_file'] = str(OUTPUT_DIR / f"{safe_name}_specification.lean")
        return result
    
    try:
        if len(tests) > SAMPLE_PER_GROUP:
            print(f"  Sampling {SAMPLE_PER_GROUP} from {len(tests)} tests")
            tests = tests[:SAMPLE_PER_GROUP]
        
        current_prompt = build_specification_prompt(function_name, tests)
        
        iteration = 0
        success = False
        lean_code = None
        
        while not success and iteration < MAX_REFINEMENT_ITERATIONS:
            iteration += 1
            print(f"\n  --- Iteration {iteration}/{MAX_REFINEMENT_ITERATIONS} ---")
            
            print(f"  Calling GPT-4 Turbo...")
            lean_code, usage = call_gpt4(current_prompt, max_tokens=2048)
            cost = estimate_cost(usage)
            result['total_cost'] += cost
            metadata['total_cost'] += cost
            print(f"  Cost: ${cost:.4f} | Tokens: in={usage['prompt_tokens']}, out={usage['completion_tokens']}")
            
            lean_code = clean_lean_output(lean_code)
            
            safe_name = function_name.replace(".", "_")
            lean_file = OUTPUT_DIR / f"{safe_name}_specification.lean"
            with lean_file.open('w', encoding='utf-8') as f:
                f.write(lean_code)
            
            result['specification_file'] = str(lean_file)
            print(f"  Saved specification to: {lean_file.name}")
            
            if not verify_enabled:
                print(f"   Verification disabled (Lean 4 not available)")
                result['success'] = None
                break
            
            success, output = verify_lean4_code(lean_file)
            result['iterations'] = iteration
            
            if success:
                print(f"   Specification verified successfully (no errors, no warnings)!")
                refinement_engine.record_success(lean_code)
                break
            else:
                # NEW: More detailed failure reporting
                if 'unused variable' in output or 'unused argument' in output:
                    print(f"   LINTER WARNING detected - triggering refinement")
                else:
                    print(f"  ✗ COMPILATION ERROR detected - triggering refinement")
            
                result['errors'].append({
                    'iteration': iteration,
                    'error': output[:500]
                })
                
                # Analyze error and refine prompt
                print(f"   Analyzing error/warning...")
                error_analysis = refinement_engine.analyze_compilation_error(output)
                print(f"   Error type identified: {error_analysis['error_type']}")
                print(f"  🔧 Problematic code: {error_analysis['problematic_code'][:3]}")
                
                result['refinement_history'].append({
                    'iteration': iteration,
                    'error_type': error_analysis['error_type'],
                    'is_warning': error_analysis.get('is_warning', False),
                    'adjustments': error_analysis['prompt_adjustments']
                })
                
                # Refine prompt for next iteration
                if iteration < MAX_REFINEMENT_ITERATIONS:
                    print(f"  Refining prompt with {len(error_analysis['prompt_adjustments'])} adjustments...")
                    current_prompt = refinement_engine.refine_prompt(
                        current_prompt, error_analysis, iteration, function_name
                    )
                else:
                    print(f"   Max iterations ({MAX_REFINEMENT_ITERATIONS}) reached")
        
        result['success'] = success
        
        if not success and verify_enabled:
            print(f"   Specification generated but not verified after {iteration} iterations")
            print(f"   Manual review recommended")
    
    except Exception as e:
        error_msg = f"Specification generation failed: {e}"
        print(f"  {error_msg}")
        result['errors'].append({'error': error_msg, 'iteration': iteration})
        metadata['errors_encountered'].append({
            'timestamp': datetime.now().isoformat(),
            'function': function_name,
            'error': error_msg,
            'stage': 'generate_specification'
        })
    
    return result

def save_metadata():
    """Save comprehensive metadata for reproducibility"""
    metadata['refinement_engine_state'] = {
        'common_errors': dict(refinement_engine.knowledge_base['common_errors']),
        'working_constructs': list(refinement_engine.knowledge_base['working_constructs']),
        'successful_patterns_count': len(refinement_engine.knowledge_base['successful_patterns'])
    }
    
    metadata_file = OUTPUT_DIR / 'phase2_metadata.json'
    with metadata_file.open('w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"\n Metadata saved: {metadata_file}")

def generate_summary_report():
    """Generate comprehensive summary report for Phase 2"""
    total_specs = len(metadata['specifications_generated'])
    skipped = len([s for s in metadata['specifications_generated'] if s.get('skipped', False)])
    processed = total_specs - skipped
    successful = len([s for s in metadata['specifications_generated'] if s['success'] is True])
    failed = len([s for s in metadata['specifications_generated'] if s['success'] is False])
    
    avg_iterations = sum(s['iterations'] for s in metadata['specifications_generated'] if not s.get('skipped', False)) / processed if processed > 0 else 0
    
    report = f"""# Phase 2 - Specification Generation Report (Iterative Refinement)

## Project Information
- **Team**: {metadata['team']}
- **Lead**: {metadata['lead']}
- **Phase**: {metadata['phase']}
- **Timestamp**: {metadata['timestamp']}

## Configuration
- **GPT Model**: {metadata['configuration']['gpt_model']}
- **Sample Size**: {metadata['configuration']['sample_per_group']} tests per function
- **Max Refinement Iterations**: {metadata['configuration']['max_refinement_iterations']}

## Innovation: Iterative Prompt Refinement
This implementation uses an intelligent learning loop:
1. Generate specification from unit tests
2. Verify with Lean 4 compiler
3. **Analyze compilation errors to identify prompt issues**
4. **Refine prompt with learned corrections**
5. **Repeat until verification succeeds or max iterations reached**

## Results Summary
- **Total Functions**: {total_specs}
- **Skipped (already exist)**: {skipped}
- **Processed**: {processed}
- **Successfully Verified**: {successful} ({successful/processed*100:.1f}% if processed > 0 else 0)
- **Failed Verification**: {failed}
- **Average Iterations per Function**: {avg_iterations:.1f}
- **Total API Cost**: ${metadata['total_cost']:.4f}

## Specifications Generated

"""
    
    for spec in metadata['specifications_generated']:
        if spec.get('skipped', False):
            status = " SKIPPED (already exists)"
        elif spec['success'] is True:
            status = " VERIFIED"
        elif spec['success'] is False:
            status = " UNVERIFIED"
        else:
            status = " NOT VERIFIED (Lean 4 unavailable)"
            
        report += f"### {spec['function']} - {status}\n"
        
        if not spec.get('skipped', False):
            report += f"- Tests used: {spec['tests_used']}\n"
            report += f"- Refinement iterations: {spec['iterations']}\n"
            report += f"- Cost: ${spec['total_cost']:.4f}\n"
        
        report += f"- File: {spec['specification_file']}\n"
        
        if spec.get('refinement_history'):
            report += f"- Refinements applied:\n"
            for ref in spec['refinement_history']:
                report += f"  - Iteration {ref['iteration']}: {ref['error_type']}\n"
        
        if spec.get('errors'):
            report += f"- Errors: {len(spec['errors'])} compilation failures\n"
        report += "\n"
    
    if metadata['learned_patterns']['successful_patterns']:
        report += f"## Learned Patterns (Knowledge Base)\n\n"
        report += f"### Successful Patterns ({len(metadata['learned_patterns']['successful_patterns'])})\n"
        for pattern in metadata['learned_patterns']['successful_patterns'][:5]:
            report += f"- {', '.join(pattern['patterns'])}\n"
        report += "\n"
    
    if metadata['prompt_refinements']:
        report += f"## Prompt Refinements Applied ({len(metadata['prompt_refinements'])})\n\n"
        refinement_types = defaultdict(int)
        for ref in metadata['prompt_refinements']:
            refinement_types[ref['error_type']] += 1
        
        for error_type, count in sorted(refinement_types.items(), key=lambda x: x[1], reverse=True):
            report += f"- {error_type}: {count} refinements\n"
        report += "\n"
    
    if metadata['errors_encountered']:
        report += f"## Errors Encountered ({len(metadata['errors_encountered'])})\n\n"
        for error in metadata['errors_encountered'][:10]:
            report += f"- **{error.get('stage', 'unknown')}**: {error.get('error', 'unknown')[:100]}...\n"
        report += "\n"
    
    report += f"""
## Next Steps (Phase 3)
1.  Review {successful} verified specifications
2.  Manually fix {failed} unverified specifications (if any)
3. Extract patterns from successful specifications
4. Proceed to proof generation
5. Evaluate against full test suite

## Key Insights
- **Iterative refinement** {"achieved " + str(successful) + " successful verifications" if successful > 0 else "in progress"}
- **Average {avg_iterations:.1f} iterations** per function
- **Knowledge base** accumulated {len(refinement_engine.knowledge_base['working_constructs'])} working patterns
- **Learning from failures** enabled continuous improvement
- **Skip logic** avoided redundant regeneration

## Output Location
- Specifications: `{OUTPUT_DIR}`
- Metadata: `{OUTPUT_DIR / 'phase2_metadata.json'}`
- Summary: `{OUTPUT_DIR / 'phase2_summary.md'}`

---
**Phase 2 Complete**
"""
    
    report_file = OUTPUT_DIR / 'phase2_summary.md'
    with report_file.open('w', encoding='utf-8') as f:
        f.write(report)
    
    print(f" Summary report saved: {report_file}")
    print(f"\n{report}")

def main():
    """
    Main execution for Phase 2: Specification Generation with Iterative Refinement
    Following project proposal
    """
    print(f"""
+===============================================================+
|  Phase 2: Iterative Specification Generation                 |
|  Generating Formal Specifications with Real-Time Refinement  |
+===============================================================+

 Input Directory: {INPUT_DIR}
 Output Directory: {OUTPUT_DIR}
 Environment File: {ENV_FILE}
 Max Refinement Iterations: {MAX_REFINEMENT_ITERATIONS}
    """)
    
    print("Checking prerequisites...")
    
    api_key = get_openai_api_key()
    if api_key:
        print(f" OpenAI API key found")
    else:
        print(" OpenAI API key not found")
        print("  Add OPENAI_API_KEY to .env file")
        return
    
    lean4_available = check_lean4_installed()
    
    if not lean4_available:
        print("\n Lean 4 compiler not available")
        print("  Specifications will be generated WITHOUT verification")
        print("  Prompt refinement will NOT work without Lean 4")
        print("\n  To enable full functionality:")
        print("  1. Install Lean 4: https://leanprover.github.io/lean4/doc/setup.html")
        print("  2. Or use Docker: docker pull leanprover/lean4:latest")
        print("  3. Or use web playground: https://live.lean-lang.org/")
        response = input("\n  Continue without verification? (y/n): ")
        if response.lower() != 'y':
            return
    
    if openai is None:
        print("\n openai package not installed")
        print("  Run: pip install openai")
        return
    
    print("\n Prerequisites met\n")
    
    print("="*70)
    print("PHASE 2.1: FUNCTION SELECTION")
    print("="*70)
    
    # EXPANDED: Based on collection_summary_v2.md
    pilot_functions = [
        # Tier 1: High-priority (>100 tests) - String operations
        "isEmpty",      # 147 tests - simplest boolean
        "contains",     # 146 tests - search boolean
        
        # Tier 2: Medium-priority (50-100 tests) - String + Integer
        "valueOf",      # 82 tests - type conversion (String + Integer combined)
        "subtraction",  # 80 tests - integer operation
        "addition",     # 77 tests - integer operation
        
        # Tier 3: Ready for generation (20-50 tests) - String operations
        "indexOf",      # 41 tests - search with position
        "length",       # 35 tests - simple property
        "lastIndexOf",  # 28 tests - reverse search
        "compareTo",    # 25 tests - comparison
        "equals",       # 25 tests - equality check
        
        # Tier 4: Additional functions (10-20 tests)
        "replace",      # 18 tests - string modification
        "division",     # 17 tests - integer operation
        "format",       # 12 tests - string formatting
        "startsWith",   # 12 tests - prefix check
    ]
    
    print(f"\nExtended pilot functions selected: {len(pilot_functions)}")
    print(f"\nTier 1 (>100 tests): isEmpty, contains")
    print(f"Tier 2 (50-100 tests): valueOf, subtraction, addition")
    print(f"Tier 3 (20-50 tests): indexOf, length, lastIndexOf, compareTo, equals")
    print(f"Tier 4 (10-20 tests): replace, division, format, startsWith")
    
    # Check existing specifications
    existing_count = sum(1 for func in pilot_functions if check_specification_exists(func))
    new_count = len(pilot_functions) - existing_count
    
    print(f"\n Status:")
    print(f"  - Total functions: {len(pilot_functions)}")
    print(f"  - Already exist: {existing_count}")
    print(f"  - Will generate: {new_count}")
    
    if lean4_available:
        print(f"\n Iterative refinement ENABLED (up to {MAX_REFINEMENT_ITERATIONS} iterations per function)")
    else:
        print(f"\n Iterative refinement DISABLED (Lean 4 not available)")
    
    estimated_cost_min = new_count * 0.05 * MAX_REFINEMENT_ITERATIONS
    estimated_cost_max = new_count * 0.15 * MAX_REFINEMENT_ITERATIONS
    print(f"\nEstimated cost for {new_count} new specifications: ${estimated_cost_min:.2f} - ${estimated_cost_max:.2f}")
    
    response = input("\nProceed? (y/n): ")
    if response.lower() != 'y':
        print("Aborted by user")
        return
    
    print("\n" + "="*70)
    print("PHASE 2.2: SPECIFICATION GENERATION WITH ITERATIVE REFINEMENT")
    print("="*70)
    
    for function_name in pilot_functions:
        tests = load_function_tests(function_name)
        if not tests:
            print(f" Skipping {function_name}: no tests found")
            continue
        
        if len(tests) < MIN_TESTS_FOR_ANALYSIS:
            print(f" Skipping {function_name}: insufficient tests ({len(tests)} < {MIN_TESTS_FOR_ANALYSIS})")
            continue
        
        result = generate_specification_with_refinement(
            function_name, tests, 
            verify_enabled=lean4_available,
            skip_if_exists=True
        )
        metadata['specifications_generated'].append(result)
        
        save_metadata()
    
    print("\n" + "="*70)
    print("PHASE 2.3: SUMMARY GENERATION")
    print("="*70)
    
    save_metadata()
    generate_summary_report()
    
    total_specs = len(metadata['specifications_generated'])
    skipped = len([s for s in metadata['specifications_generated'] if s.get('skipped', False)])
    successful = len([s for s in metadata['specifications_generated'] if s['success'] is True])
    processed = total_specs - skipped
    
    print("\n" + "="*70)
    print(" PHASE 2 COMPLETE")
    print("="*70)
    print(f"""
 Summary:
   Total functions: {total_specs}
   Skipped (already exist): {skipped}
   Processed: {processed}
   Successfully verified: {successful}
   Refinement iterations used: {sum(s['iterations'] for s in metadata['specifications_generated'] if not s.get('skipped', False))}
   Total cost: ${metadata['total_cost']:.4f}
   
 Output Location: {OUTPUT_DIR}

 Next Steps:
   1. Review: {OUTPUT_DIR / 'phase2_summary.md'}
   2. Inspect {successful} verified specifications
   3. Manually fix any remaining unverified specs
   4. Proceed to Phase 3: Proof generation

 Phase 2 Status: {' SUCCESS' if successful == processed else ' PARTIAL SUCCESS' if successful > 0 else ' NEEDS REVIEW'}

 Innovation Highlights:
   - Iterative prompt refinement with real-time learning
   - Knowledge base accumulation across functions
   - Smart skip logic avoids redundant regeneration
   - Reproducibility standards maintained
    """)

if __name__ == "__main__":
    main()