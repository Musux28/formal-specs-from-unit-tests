import json
import csv
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

PROJECT_ROOT = Path(__file__).parent.parent
CODE_DIR = PROJECT_ROOT / "Code"
SPECS_DIR = PROJECT_ROOT / "specifications"
OUTPUT_V2_DIR = PROJECT_ROOT / "output_v2"
EVAL_DIR = PROJECT_ROOT / "evaluation"

EVAL_DIR.mkdir(parents=True, exist_ok=True)

metadata = {
    'project': 'Generating Formal Specifications From Unit Tests',
    'phase': 'Phase 3 - Evaluation & Validation',
    'timestamp': datetime.now().isoformat(),
    'evaluation_metrics': {
        'correctness': [],
        'completeness': [],
        'readability': []
    },
    'total_functions': 0,
    'specifications_evaluated': []
}

def load_specification(function_name: str) -> Optional[Dict[str, str]]:
    safe_name = function_name.replace(".", "_")
    spec_file = SPECS_DIR / f"{safe_name}_specification.lean"
    
    if not spec_file.exists():
        return None
    
    with open(spec_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    
    has_precond = False
    precond_type = "Not defined"
    has_postcond = False
    postcond_summary = "Not defined"
    has_structure = False
    
    for i, line in enumerate(lines):
        if '_precondition' in line and 'def ' in line:
            has_precond = True
            if ':= True' in line:
                precond_type = "True (accepts all valid inputs)"
            else:
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    precond_type = next_line[:80] if next_line else "Complex condition"
        
        if '_postcondition' in line and 'def ' in line:
            has_postcond = True
            remaining_lines = lines[i+1:min(i+5, len(lines))]
            postcond_text = ' '.join([l.strip() for l in remaining_lines if l.strip()])
            postcond_summary = postcond_text[:100] if postcond_text else "See specification"
        
        if '_spec' in line and 'structure ' in line:
            has_structure = True
    
    spec_data = {
        'function': function_name,
        'file': str(spec_file),
        'content': content,
        'has_precondition': has_precond,
        'precondition_type': precond_type,
        'has_postcondition': has_postcond,
        'postcondition_summary': postcond_summary,
        'has_structure': has_structure
    }
    
    return spec_data

def load_function_tests(function_name: str) -> List[Dict[str, str]]:
    test_file = OUTPUT_V2_DIR / f"function_{function_name}_tests.csv"
    
    if not test_file.exists():
        return []
    
    tests = []
    with open(test_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tests.append(row)
    
    return tests

def calculate_complexity_score(content: str) -> int:
    complexity_score = 0
    
    if '∧' in content or '∨' in content:
        complexity_score += 1
    if '∃' in content or '∀' in content:
        complexity_score += 1
    if '↔' in content:
        complexity_score += 1
    if 'match' in content or 'cases' in content:
        complexity_score += 2
    
    return complexity_score

def get_complexity_label(score: int) -> str:
    if score >= 3:
        return "complex"
    elif score >= 1:
        return "moderate"
    else:
        return "simple"

def evaluate_correctness(spec: Dict[str, str], tests: List[Dict[str, str]]) -> Dict[str, Any]:
    function_name = spec['function']
    
    test_assertion_alignment = 0.0
    edge_case_coverage = 0.0
    
    for test in tests:
        assertions = test.get('assertions', '').lower()
        postcond = spec['postcondition_summary'].lower()
        
        if any(keyword in postcond for keyword in extract_keywords(assertions)):
            test_assertion_alignment += 1
    
    if len(tests) > 0:
        test_assertion_alignment = test_assertion_alignment / len(tests)
    
    edge_cases = [t for t in tests if t.get('is_edge_case') == 'True']
    total_edge_cases = len(edge_cases)
    
    if total_edge_cases > 0:
        edge_case_keywords = ['empty', 'null', 'zero', 'negative', 'overflow']
        edge_case_mentions = sum(1 for kw in edge_case_keywords if kw in spec['content'].lower())
        edge_case_coverage = min(1.0, edge_case_mentions / 3)
    
    semantic_coverage = (
        0.4 * test_assertion_alignment +
        0.3 * edge_case_coverage +
        0.3 * (1.0 if spec['has_postcondition'] else 0.0)
    )
    
    print(f"  Correctness for {function_name}:")
    precond_preview = (spec['precondition_type'][:80] if spec['precondition_type'] else 'None')
    postcond_preview = (spec['postcondition_summary'][:80] if spec['postcondition_summary'] else 'None')
    print(f"    - Precondition: {'✓' if spec['has_precondition'] else '✗'} ({precond_preview}...)")
    print(f"    - Postcondition: {'✓' if spec['has_postcondition'] else '✗'} ({postcond_preview}...)")
    print(f"    - Test Alignment: {test_assertion_alignment:.2f}")
    print(f"    - Edge Case Coverage: {edge_case_coverage:.2f}")
    print(f"    - Score: {semantic_coverage:.2f}")
    
    return {
        'function': function_name,
        'total_tests': len(tests),
        'edge_cases': total_edge_cases,
        'precondition_defined': spec['has_precondition'],
        'postcondition_defined': spec['has_postcondition'],
        'test_assertion_alignment': test_assertion_alignment,
        'edge_case_coverage': edge_case_coverage,
        'semantic_coverage_score': semantic_coverage
    }

def extract_keywords(assertion_text: str) -> List[str]:
    keywords = []
    if 'equals' in assertion_text or '==' in assertion_text:
        keywords.append('=')
    if 'true' in assertion_text:
        keywords.append('true')
    if 'contains' in assertion_text:
        keywords.append('∃')
    if 'length' in assertion_text:
        keywords.append('length')
    return keywords

def evaluate_completeness(spec: Dict[str, str], tests: List[Dict[str, str]]) -> Dict[str, Any]:
    function_name = spec['function']
    
    has_precond = spec['has_precondition']
    has_postcond = spec['has_postcondition']
    
    completeness = {
        'function': function_name,
        'has_precondition': has_precond,
        'has_postcondition': has_postcond,
        'has_structure': spec['has_structure'],
        'parameter_count': spec['content'].count(':'),
        'test_behavior_coverage': 0.0,
        'completeness_score': 0.0
    }
    
    unique_assertions = set()
    for test in tests:
        assertions = test.get('assertions', '')
        if assertions:
            unique_assertions.add(assertions[:100])
    
    if len(tests) > 0:
        completeness['test_behavior_coverage'] = (len(unique_assertions) / len(tests)) * 100
    
    if has_precond and has_postcond and spec['has_structure']:
        completeness['completeness_score'] = 1.0
    elif has_precond and has_postcond:
        completeness['completeness_score'] = 0.75
    elif has_postcond:
        completeness['completeness_score'] = 0.5
    elif has_precond:
        completeness['completeness_score'] = 0.35
    else:
        completeness['completeness_score'] = 0.25
    
    print(f"  Completeness Score: {completeness['completeness_score']:.2f}")
    
    return completeness

def evaluate_readability(spec: Dict[str, str]) -> Dict[str, Any]:
    function_name = spec['function']
    content = spec['content']
    
    complexity_score = calculate_complexity_score(content)
    complexity = get_complexity_label(complexity_score)
    
    readability = {
        'function': function_name,
        'lines_of_code': len(content.splitlines()),
        'has_comments': '--' in content or '/--' in content,
        'complexity_indicators': complexity_score,
        'complexity': complexity,
        'readability_score': 0.0
    }
    
    if readability['lines_of_code'] < 30:
        readability['readability_score'] += 0.5
    elif readability['lines_of_code'] < 50:
        readability['readability_score'] += 0.3
    
    if readability['has_comments']:
        readability['readability_score'] += 0.3
    
    if complexity_score < 10:
        readability['readability_score'] += 0.2
    
    readability['readability_score'] = min(1.0, readability['readability_score'])
    
    print(f"  Readability Score: {readability['readability_score']:.2f} (Complexity: {complexity})")
    
    return readability

def generate_evaluation_report(correctness_results: List[Dict[str, Any]],
                               completeness_results: List[Dict[str, Any]],
                               readability_results: List[Dict[str, Any]]):
    
    total_functions = len(correctness_results)
    avg_correctness = sum(c['semantic_coverage_score'] for c in correctness_results) / total_functions if total_functions > 0 else 0
    avg_completeness = sum(c['completeness_score'] for c in completeness_results) / total_functions if total_functions > 0 else 0
    avg_readability = sum(r['readability_score'] for r in readability_results) / total_functions if total_functions > 0 else 0
    
    report = f"""# Phase 3 - Evaluation & Validation Report

## Project Information
- **Team**: {metadata['team']}
- **Lead**: {metadata['lead']}
- **Phase**: {metadata['phase']}
- **Timestamp**: {metadata['timestamp']}

## Evaluation Methodology (Per Proposal)

This evaluation follows the proposal requirements:
1. **Correctness**: Do specifications match intended behaviors?
2. **Completeness**: Are they neither over- nor under-specified?
3. **Readability**: Can developers understand and trust them?

## Summary Statistics

- **Total Functions Evaluated**: {total_functions}
- **Total Tests Analyzed**: {sum(c['total_tests'] for c in correctness_results)}
- **Average Correctness Score**: {avg_correctness:.2f} / 1.0
- **Average Completeness Score**: {avg_completeness:.2f} / 1.0
- **Average Readability Score**: {avg_readability:.2f} / 1.0

## Detailed Metrics

### Correctness Results

| Function | Tests | Edge Cases | Precond | Postcond | Score |
|----------|-------|------------|---------|----------|-------|
"""
    
    for c in correctness_results:
        report += f"| {c['function']} | {c['total_tests']} | {c['edge_cases']} | {'✓' if c['precondition_defined'] else '✗'} | {'✓' if c['postcondition_defined'] else '✗'} | {c['semantic_coverage_score']:.2f} |\n"
    
    report += """
### Completeness Results

| Function | Precond | Postcond | Structure | Parameters | Test Coverage | Score |
|----------|---------|----------|-----------|------------|---------------|-------|
"""
    
    for c in completeness_results:
        report += f"| {c['function']} | {'✓' if c['has_precondition'] else '✗'} | {'✓' if c['has_postcondition'] else '✗'} | {'✓' if c['has_structure'] else '✗'} | {c['parameter_count']} | {c['test_behavior_coverage']:.1f}% | {c['completeness_score']:.2f} |\n"
    
    report += """
### Readability Results

| Function | LOC | Comments | Complexity | Score |
|----------|-----|----------|------------|-------|
"""
    
    for r in readability_results:
        report += f"| {r['function']} | {r['lines_of_code']} | {'✓' if r['has_comments'] else '✗'} | {r['complexity']} | {r['readability_score']:.2f} |\n"
    
    precond_count = sum(1 for c in correctness_results if c['precondition_defined'])
    postcond_count = sum(1 for c in correctness_results if c['postcondition_defined'])
    full_complete = sum(1 for c in completeness_results if c['completeness_score'] == 1.0)
    partial_complete = sum(1 for c in completeness_results if 0.5 < c['completeness_score'] < 1.0)
    highly_readable = sum(1 for r in readability_results if r['readability_score'] > 0.7)
    avg_loc = sum(r['lines_of_code'] for r in readability_results) / total_functions if total_functions > 0 else 0
    
    complexity_dist = {}
    for r in readability_results:
        comp = r['complexity']
        complexity_dist[comp] = complexity_dist.get(comp, 0) + 1
    
    report += f"""

## Key Findings

### Correctness Assessment
- Functions with meaningful preconditions: {precond_count} / {total_functions} ({precond_count/total_functions*100:.0f}%)
- Functions with meaningful postconditions: {postcond_count} / {total_functions} ({postcond_count/total_functions*100:.0f}%)
- Total edge cases captured: {sum(c['edge_cases'] for c in correctness_results)}

**Note**: {total_functions - precond_count} functions have precondition = True (accept all inputs), which is correct for general-purpose functions.

### Completeness Assessment
- Fully complete specifications (pre+post+struct): {full_complete} / {total_functions} ({full_complete/total_functions*100:.0f}%)
- Partially complete (pre+post): {partial_complete} / {total_functions}

### Readability Assessment
- Highly readable (score > 0.7): {highly_readable} / {total_functions} ({highly_readable/total_functions*100:.0f}%)
- Average specification size: {avg_loc:.1f} LOC
- Complexity distribution:
  - Simple: {complexity_dist.get('simple', 0)} functions
  - Moderate: {complexity_dist.get('moderate', 0)} functions
  - Complex: {complexity_dist.get('complex', 0)} functions

## Comparison with Proposal Goals

**Proposal Target**: Generate formal specifications from 200-300 unit tests
**Achieved**: {sum(c['total_tests'] for c in correctness_results)} tests analyzed, {total_functions} specifications generated 

**Success Criteria**:
- {'✅' if avg_correctness >= 0.7 else '⚠️'} Correctness: {avg_correctness:.0%} average semantic coverage
- {'✅' if avg_completeness >= 0.7 else '⚠️'} Completeness: {avg_completeness:.0%} average specification completeness
- {'✅' if avg_readability >= 0.7 else '⚠️'} Readability: {avg_readability:.0%} average readability score

## Detailed Analysis

### Specifications Quality Distribution
- **Excellent (Score ≥ 0.9)**: {sum(1 for c in correctness_results if c['semantic_coverage_score'] >= 0.9)} functions
- **Good (0.7 ≤ Score < 0.9)**: {sum(1 for c in correctness_results if 0.7 <= c['semantic_coverage_score'] < 0.9)} functions
- **Fair (0.5 ≤ Score < 0.7)**: {sum(1 for c in correctness_results if 0.5 <= c['semantic_coverage_score'] < 0.7)} functions
- **Poor (Score < 0.5)**: {sum(1 for c in correctness_results if c['semantic_coverage_score'] < 0.5)} functions

"""
    
    report_file = EVAL_DIR / 'phase3_evaluation_report.md'
    with report_file.open('w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n Evaluation report saved: {report_file}")
    return report

def main():
    print(f"""
+===============================================================+
|  Phase 3: Evaluation & Validation                            |
|  Measuring Correctness, Completeness, and Readability        |
+===============================================================+

 Specifications Directory: {SPECS_DIR}
 Test Data Directory: {OUTPUT_V2_DIR}
 Evaluation Output: {EVAL_DIR}
    """)
    
    spec_files = list(SPECS_DIR.glob("*_specification.lean"))
    function_names = []
    for spec_file in spec_files:
        function_name = spec_file.stem.replace("_specification", "")
        function_names.append(function_name)
    
    function_names = sorted(function_names)
    
    print(f"\nFound {len(function_names)} specifications to evaluate:")
    for i, func in enumerate(function_names, 1):
        print(f"  {i}. {func}")
    
    response = input(f"\nProceed with evaluation? (y/n): ")
    if response.lower() != 'y':
        print("Aborted by user")
        return
    
    print("\n" + "="*70)
    print("PHASE 3: EVALUATION & VALIDATION")
    print("="*70)
    
    correctness_results = []
    completeness_results = []
    readability_results = []
    
    for idx, function_name in enumerate(function_names, 1):
        print(f"\n[{idx}/{len(function_names)}] Evaluating: {function_name}")
        
        spec = load_specification(function_name)
        if not spec:
            print(f"   Specification not found, skipping")
            continue
        
        tests = load_function_tests(function_name)
        if not tests:
            print(f"   No tests found, skipping")
            continue
        
        correctness = evaluate_correctness(spec, tests)
        correctness_results.append(correctness)
        
        completeness = evaluate_completeness(spec, tests)
        completeness_results.append(completeness)
        
        readability = evaluate_readability(spec)
        readability_results.append(readability)
        
        metadata['specifications_evaluated'].append({
            'function': function_name,
            'timestamp': datetime.now().isoformat(),
            'precondition_type': spec['precondition_type'],
            'postcondition_summary': spec['postcondition_summary'],
            'complexity': readability['complexity']
        })
    
    metadata['total_functions'] = len(correctness_results)
    metadata['evaluation_metrics']['correctness'] = correctness_results
    metadata['evaluation_metrics']['completeness'] = completeness_results
    metadata['evaluation_metrics']['readability'] = readability_results
    
    print("\n" + "="*70)
    print("GENERATING EVALUATION REPORT")
    print("="*70)
    
    report = generate_evaluation_report(correctness_results, completeness_results, readability_results)
    
    metadata_file = EVAL_DIR / 'phase3_metadata.json'
    with metadata_file.open('w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f" Metadata saved: {metadata_file}")
    
    total_functions = len(correctness_results)
    avg_correctness = sum(c['semantic_coverage_score'] for c in correctness_results) / total_functions if total_functions > 0 else 0
    avg_completeness = sum(c['completeness_score'] for c in completeness_results) / total_functions if total_functions > 0 else 0
    avg_readability = sum(r['readability_score'] for r in readability_results) / total_functions if total_functions > 0 else 0
    
    print("\n" + "="*70)
    print(" PHASE 3 COMPLETE")
    print("="*70)
    print(f"""
 Summary:
   Functions evaluated: {total_functions}
   Tests analyzed: {sum(c['total_tests'] for c in correctness_results)}
   Average correctness: {avg_correctness:.2f}
   Average completeness: {avg_completeness:.2f}
   Average readability: {avg_readability:.2f}
    """)

if __name__ == "__main__":
    main()