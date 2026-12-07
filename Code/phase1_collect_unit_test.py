import os
import requests
import json
import re
import time
from pathlib import Path
import subprocess
import csv
from datetime import datetime
from dotenv import load_dotenv

# Get project root directory (parent of Code directory)
PROJECT_ROOT = Path(__file__).parent.parent
CODE_DIR = PROJECT_ROOT / "Code"
OUTPUT_DIR = PROJECT_ROOT / "output_v2"
COLLECTED_REPOS_DIR = PROJECT_ROOT / "collected_repos_v2"

# Load environment variables from .env file in Code directory
ENV_FILE = CODE_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE)

class ImprovedUnitTestCollector:
    def __init__(self, github_token=None):
        self.github_token = github_token
        self.headers = {'Authorization': f'token {github_token}'} if github_token else {}
        self.base_url = "https://api.github.com"
        self.collected_tests = []
        self.metadata = {
            'collection_timestamp': datetime.now().isoformat(),
            'github_token_used': bool(github_token),
            'repositories_processed': [],
            'search_parameters': {},
            'extraction_parameters': {},
            'collection_statistics': {},
            'errors_encountered': [],
            'version': '2.0_improved',
            'project_root': str(PROJECT_ROOT),
            'output_directory': str(OUTPUT_DIR)
        }
    
    def search_repositories(self, min_stars=100, max_repos=20):
        """
        Search for high-quality Java repositories with more lenient criteria
        to collect more tests
        """
        self.metadata['search_parameters'] = {
            'min_stars': min_stars,
            'max_repos': max_repos,
            'language': 'java',
            'search_queries': [],
            'target_libraries': ['Apache Commons', 'Guava', 'Spring Framework', 'String Utilities']
        }
        
        popular_repos = []
        
        # EXPANDED and PRIORITIZED targeted repos list
        # These are known to have extensive String/Integer tests
        targeted_repos = [
            # High priority - known to have many String/Integer tests
            "apache/commons-lang",      # Already collected: 198 tests
            "google/guava",             # Expected: 200+ tests
            "apache/commons-text",      # Expected: 80+ tests
            "apache/commons-io",        # Expected: 60+ tests
            "apache/commons-codec",     # Expected: 40+ tests
            "apache/commons-collections", # Expected: 50+ tests
            
            # Medium priority - good utility libraries
            "square/okhttp",            # Expected: 60+ tests
            "alibaba/fastjson",         # Expected: 100+ tests (JSON = strings)
            "FasterXML/jackson-databind", # Expected: 80+ tests
            "jhy/jsoup",                # HTML parsing = string operations
            
            # Additional repositories for diversity
            "apache/commons-validator",
            "square/retrofit",
            "greenrobot/EventBus",
            "ReactiveX/RxJava",
            "google/gson",              # JSON = strings
            "square/moshi",
            "spring-projects/spring-framework",
        ]
        
        print(f"Targeting {len(targeted_repos)} high-quality repositories...")
        print(f"Note: First repo (commons-lang) already collected, will use cached version\n")
        
        # Add targeted repos directly
        for repo_name in targeted_repos:
            try:
                url = f"{self.base_url}/repos/{repo_name}"
                response = requests.get(url, headers=self.headers, timeout=10)
                
                if response.status_code == 200:
                    repo = response.json()
                    repo_info = {
                        'name': repo['name'],
                        'full_name': repo['full_name'],
                        'clone_url': repo['clone_url'],
                        'stars': repo['stargazers_count'],
                        'language': repo['language'],
                        'size': repo['size'],
                        'updated_at': repo['updated_at'],
                        'source': 'targeted'
                    }
                    popular_repos.append(repo_info)
                    print(f" Added: {repo['full_name']} ({repo['stargazers_count']:,} stars)")
                elif response.status_code == 403:
                    print(f" Rate limit hit, waiting 60 seconds...")
                    time.sleep(60)
                    continue
                else:
                    print(f" Failed to fetch {repo_name}: HTTP {response.status_code}")
                
                time.sleep(0.5)  # Reduced from 1s to speed up
            except Exception as e:
                print(f" Error fetching {repo_name}: {e}")
                continue
        
        self.metadata['search_parameters']['repositories_found'] = len(popular_repos)
        print(f"\n Successfully found {len(popular_repos)} repositories to process")
        return popular_repos
    
    def clone_repository(self, repo_url, local_path):
        """Clone repository to local directory with better error handling"""
        try:
            print(f"  Cloning from {repo_url}...")
            result = subprocess.run(
                ['git', 'clone', '--depth', '1', repo_url, str(local_path)], 
                check=True, 
                capture_output=True, 
                timeout=300,
                text=True
            )
            print(f"   Clone successful")
            return True
        except subprocess.CalledProcessError as e:
            error_msg = f"Failed to clone {repo_url}: {e.stderr}"
            print(f"  ✗ {error_msg}")
            self.metadata['errors_encountered'].append({
                'timestamp': datetime.now().isoformat(),
                'error': error_msg,
                'repository': repo_url,
                'type': 'clone_failed'
            })
            return False
        except subprocess.TimeoutExpired:
            error_msg = f"Timeout cloning {repo_url} (>5 minutes)"
            print(f"  ✗ {error_msg}")
            self.metadata['errors_encountered'].append({
                'timestamp': datetime.now().isoformat(),
                'error': error_msg,
                'repository': repo_url,
                'type': 'clone_timeout'
            })
            return False
        except Exception as e:
            error_msg = f"Unexpected error cloning {repo_url}: {str(e)}"
            print(f"  ✗ {error_msg}")
            self.metadata['errors_encountered'].append({
                'timestamp': datetime.now().isoformat(),
                'error': error_msg,
                'repository': repo_url,
                'type': 'clone_error'
            })
            return False
    
    def find_test_files(self, repo_path):
        """Find Java test files with expanded patterns"""
        test_files = []
        
        # EXPANDED patterns - cast wider net
        patterns = [
            "**/src/test/**/*Test.java",
            "**/src/test/**/Test*.java",
            "**/*Test.java",
            "**/test/**/*Test.java",
            "**/tests/**/*Test.java",
            "**/*Tests.java",  # Added: Some use plural
            "**/src/test/**/*.java",  # Added: All test files
        ]
        
        self.metadata['extraction_parameters']['test_file_patterns'] = patterns
        
        print(f"  Searching for test files...")
        for pattern in patterns:
            found = list(Path(repo_path).glob(pattern))
            test_files.extend(found)
        
        # Remove duplicates
        test_files = list(set(test_files))
        
        # Filter out test files from testing frameworks themselves
        filtered_files = []
        exclude_paths = ['mockito', 'junit', 'testng', 'assertj', 'hamcrest', 'easymock']
        
        for file in test_files:
            file_str = str(file).lower()
            if not any(excl in file_str for excl in exclude_paths):
                filtered_files.append(file)
        
        print(f"  Found {len(test_files)} test files, {len(filtered_files)} after filtering")
        return filtered_files
    
    def is_testing_framework_operation(self, method_body: str) -> bool:
        """
        Detect if test is PRIMARILY mocking (relaxed to allow more tests)
        Only exclude if it's ONLY mocking with NO actual operations
        """
        # Check for mocking patterns
        mock_patterns = [
            r'mock\s*\(',
            r'Mockito\.',
            r'when\s*\(',
            r'verify\s*\(',
            r'@Mock\b',
            r'@InjectMocks\b'
        ]
        
        has_mocking = any(re.search(pattern, method_body, re.IGNORECASE) for pattern in mock_patterns)
        
        if not has_mocking:
            return False
        
        # Check if there are ALSO actual String/Integer operations
        actual_ops = [
            r'\.substring\(', r'\.indexOf\(', r'\.charAt\(',
            r'\.isEmpty\(', r'\.contains\(', r'\.length\(',
            r'\.trim\(', r'\.replace\(', r'\.split\(',
            r'\.toUpperCase\(', r'\.toLowerCase\(',
            r'\.startsWith\(', r'\.endsWith\(',
            r'Integer\.parseInt\(', r'Integer\.valueOf\(',
            r'String\.format\(', r'String\.valueOf\(',
            r'\b\w+\s*[+\-*/]\s*\d+\b'
        ]
        
        has_actual_ops = any(re.search(pattern, method_body, re.IGNORECASE) for pattern in actual_ops)
        
        # RELAXED: Only exclude if ONLY mocking AND no actual operations
        return has_mocking and not has_actual_ops
    
    def extract_function_being_tested(self, method_body: str) -> str:
        """Extract the specific function being tested"""
        # String operations (expanded list)
        string_ops = {
            'substring': r'\.substring\(',
            'indexOf': r'\.indexOf\(',
            'lastIndexOf': r'\.lastIndexOf\(',
            'charAt': r'\.charAt\(',
            'length': r'\.length\(\)',
            'trim': r'\.trim\(',
            'replace': r'\.replace\(',
            'replaceAll': r'\.replaceAll\(',
            'replaceFirst': r'\.replaceFirst\(',
            'split': r'\.split\(',
            'concat': r'\.concat\(',
            'join': r'String\.join\(',
            'startsWith': r'\.startsWith\(',
            'endsWith': r'\.endsWith\(',
            'contains': r'\.contains\(',
            'toUpperCase': r'\.toUpperCase\(',
            'toLowerCase': r'\.toLowerCase\(',
            'isEmpty': r'\.isEmpty\(',
            'isBlank': r'\.isBlank\(',  # Added: Java 11+
            'equals': r'\.equals\(',
            'equalsIgnoreCase': r'\.equalsIgnoreCase\(',
            'compareTo': r'\.compareTo\(',
            'format': r'String\.format\(',
            'valueOf': r'String\.valueOf\(',
            'matches': r'\.matches\(',
            'regionMatches': r'\.regionMatches\('
        }
        
        # Integer operations (expanded list)
        integer_ops = {
            'parseInt': r'Integer\.parseInt\(',
            'valueOf': r'Integer\.valueOf\(',
            'toString': r'Integer\.toString\(',
            'compare': r'Integer\.compare\(',
            'compareUnsigned': r'Integer\.compareUnsigned\(',
            'max': r'Math\.max\(',
            'min': r'Math\.min\(',
            'abs': r'Math\.abs\(',
            'addition': r'\w+\s*\+\s*\w+',
            'subtraction': r'\w+\s*-\s*\w+',
            'multiplication': r'\w+\s*\*\s*\w+',
            'division': r'\w+\s*/\s*\w+'
        }
        
        all_ops = {**string_ops, **integer_ops}
        
        # Find first matching operation
        for op_name, pattern in all_ops.items():
            if re.search(pattern, method_body):
                return op_name
        
        return "unknown"
    
    def extract_string_integer_tests(self, file_path):
        """Extract tests with RELAXED filtering to get more tests"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            return []
        
        tests = []
        
        # Comprehensive operation patterns
        string_patterns = [
            r'\.substring\(', r'\.indexOf\(', r'\.lastIndexOf\(',
            r'\.charAt\(', r'\.length\(\)', r'\.trim\(',
            r'\.replace\(', r'\.replaceAll\(', r'\.replaceFirst\(',
            r'\.split\(', r'\.concat\(', r'String\.join\(',
            r'\.startsWith\(', r'\.endsWith\(', r'\.contains\(',
            r'\.toUpperCase\(', r'\.toLowerCase\(',
            r'\.isEmpty\(', r'\.isBlank\(',
            r'\.equals\(', r'\.equalsIgnoreCase\(',
            r'\.compareTo\(', r'String\.format\(',
            r'String\.valueOf\(', r'\.matches\(', r'\.regionMatches\('
        ]
        
        integer_patterns = [
            r'Integer\.parseInt\(', r'Integer\.valueOf\(',
            r'Integer\.toString\(', r'Integer\.compare\(',
            r'Integer\.compareUnsigned\(',
            r'Math\.max\(', r'Math\.min\(', r'Math\.abs\(',
            r'\w+\s*[+\-*/]\s*\d+'
        ]
        
        if 'operation_patterns' not in self.metadata['extraction_parameters']:
            self.metadata['extraction_parameters']['operation_patterns'] = {
                'string_patterns': string_patterns,
                'integer_patterns': integer_patterns
            }
        
        # RELAXED test method pattern - catches more variations
        test_patterns = [
            r'@Test.*?public\s+void\s+(\w+)\s*\([^)]*\)\s*\{([^}]+(?:\{[^}]*\}[^}]*)*)\}',
            r'@Test.*?void\s+(\w+)\s*\([^)]*\)\s*\{([^}]+(?:\{[^}]*\}[^}]*)*)\}',  # Missing public
        ]
        
        all_test_methods = []
        for pattern in test_patterns:
            all_test_methods.extend(re.findall(pattern, content, re.DOTALL | re.IGNORECASE))
        
        for method_name, method_body in all_test_methods:
            # Skip if ONLY framework testing (relaxed filter)
            if self.is_testing_framework_operation(method_body):
                continue
            
            # Check if involves string or integer operations
            has_string_ops = any(re.search(pattern, method_body, re.IGNORECASE) 
                               for pattern in string_patterns)
            has_integer_ops = any(re.search(pattern, method_body, re.IGNORECASE) 
                                for pattern in integer_patterns)
            
            if has_string_ops or has_integer_ops:
                test_info = self.analyze_test_method(method_name, method_body, file_path)
                if test_info and test_info['function_tested'] != 'unknown':
                    tests.append(test_info)
        
        return tests
    
    def analyze_test_method(self, method_name, method_body, file_path):
        """Analyze test method with RELAXED requirements"""
        
        # EXPANDED assertion patterns
        assertion_patterns = [
            r'assertEquals\(', r'assertTrue\(', r'assertFalse\(',
            r'assertNull\(', r'assertNotNull\(',
            r'assertThat\(', r'assertThrows\(',
            r'assertArrayEquals\(', r'assertSame\(',
            r'assertNotSame\(', r'fail\(',
            r'expect\(', r'verify\('  # Added some BDD-style
        ]
        
        assertions = []
        for pattern in assertion_patterns:
            if re.search(pattern, method_body, re.IGNORECASE):
                assertions.append(pattern)
        
        # RELAXED: Allow tests with fewer assertions
        if not assertions:
            # Check if it at least throws exceptions (implicit assertion)
            if not re.search(r'(throw|exception|error)', method_body, re.IGNORECASE):
                return None
        
        # Extract literals
        string_literals = re.findall(r'"([^"]*)"', method_body)
        integer_literals = re.findall(r'\b(\d+)\b', method_body)
        
        # Filter mock keywords (but more lenient)
        mock_keywords = ['mock', 'stub', 'spy']
        string_literals = [s for s in string_literals 
                          if not any(kw in s.lower() for kw in mock_keywords)]
        
        # Determine function
        function_tested = self.extract_function_being_tested(method_body)
        
        if function_tested == 'unknown':
            return None
        
        # Categorize operation
        string_functions = ['substring', 'indexOf', 'lastIndexOf', 'charAt', 'length', 'trim', 
                           'replace', 'replaceAll', 'replaceFirst', 'split', 'concat', 'join',
                           'startsWith', 'endsWith', 'contains', 'toUpperCase', 'toLowerCase', 
                           'isEmpty', 'isBlank', 'equals', 'equalsIgnoreCase', 'compareTo',
                           'format', 'valueOf', 'matches', 'regionMatches']
        
        integer_functions = ['parseInt', 'valueOf', 'toString', 'compare', 'compareUnsigned',
                            'max', 'min', 'abs', 'addition', 'subtraction', 'multiplication', 'division']
        
        if function_tested in string_functions:
            operation_type = "string"
        elif function_tested in integer_functions:
            operation_type = "integer"
        else:
            operation_type = "unknown"
        
        # Edge case detection
        edge_case_indicators = [
            'null', 'empty', 'blank', 'exception', 'error', 'boundary', 
            'negative', 'zero', 'max', 'min', 'overflow', 'underflow',
            'illegal', 'invalid', 'outofbounds', 'edge', 'corner'
        ]
        
        is_edge_case = any(indicator in method_name.lower() or indicator in method_body.lower() 
                          for indicator in edge_case_indicators)
        
        # RELAXED: Accept if has function and at least some literals OR assertions
        is_complete = function_tested != 'unknown' and (
            len(assertions) > 0 or 
            len(string_literals) > 0 or 
            len(integer_literals) > 0
        )
        
        return {
            'method_name': method_name,
            'file_path': str(file_path),
            'operation_type': operation_type,
            'function_tested': function_tested,
            'method_body': method_body.strip(),
            'assertions': assertions,
            'string_literals': string_literals,
            'integer_literals': integer_literals,
            'is_edge_case': is_edge_case,
            'is_complete': is_complete
        }
    
    def collect_tests_from_repos(self, target_count=800):
        """
        Collect tests with improved continuation logic
        """
        self.metadata['extraction_parameters']['target_count'] = target_count
        
        # Create directories
        COLLECTED_REPOS_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        all_tests = []
        function_counts = {}
        
        print("\n" + "="*70)
        print("COLLECTING TESTS FROM JAVA REPOSITORIES")
        print("="*70)
        
        repos = self.search_repositories(min_stars=100, max_repos=20)
        
        print(f"\n Target: {target_count} tests")
        print(f"📚 Repositories to process: {len(repos)}\n")
        
        for idx, repo in enumerate(repos, 1):
            # CRITICAL: Don't break early, process ALL repos
            print(f"\n{'='*70}")
            print(f"[{idx}/{len(repos)}] Processing: {repo['full_name']}")
            print(f"{'='*70}")
            
            try:
                repo_metadata = {
                    'name': repo['name'],
                    'full_name': repo['full_name'],
                    'clone_url': repo['clone_url'],
                    'stars': repo['stars'],
                    'processing_timestamp': datetime.now().isoformat(),
                    'test_files_found': 0,
                    'tests_extracted': 0,
                    'quality_tests_kept': 0,
                    'function_distribution': {}
                }
                
                # Clone or use cached
                repo_path = COLLECTED_REPOS_DIR / repo['name']
                if not repo_path.exists():
                    if not self.clone_repository(repo['clone_url'], repo_path):
                        print(f" Skipping {repo['name']} due to clone failure")
                        repo_metadata['clone_success'] = False
                        self.metadata['repositories_processed'].append(repo_metadata)
                        continue
                else:
                    print(f"   Using cached repository")
                
                repo_metadata['clone_success'] = True
                
                # Find test files
                test_files = self.find_test_files(repo_path)
                repo_metadata['test_files_found'] = len(test_files)
                
                if len(test_files) == 0:
                    print(f"   No test files found, skipping")
                    self.metadata['repositories_processed'].append(repo_metadata)
                    continue
                
                # Process test files
                repo_tests = 0
                for test_file in test_files:
                    tests = self.extract_string_integer_tests(test_file)
                    repo_metadata['tests_extracted'] += len(tests)
                    
                    # Filter for quality
                    quality_tests = [t for t in tests if t['is_complete']]
                    
                    all_tests.extend(quality_tests)
                    repo_metadata['quality_tests_kept'] += len(quality_tests)
                    repo_tests += len(quality_tests)
                    
                    # Track functions
                    for test in quality_tests:
                        func = test['function_tested']
                        function_counts[func] = function_counts.get(func, 0) + 1
                        repo_metadata['function_distribution'][func] = \
                            repo_metadata['function_distribution'].get(func, 0) + 1
                
                print(f"\n   Repository Summary:")
                print(f"     Test files: {repo_metadata['test_files_found']}")
                print(f"     Tests extracted: {repo_metadata['tests_extracted']}")
                print(f"     Quality tests: {repo_metadata['quality_tests_kept']}")
                print(f"     Functions: {len(repo_metadata['function_distribution'])}")
                print(f"\n   Overall Progress: {len(all_tests)}/{target_count} tests")
                
                self.metadata['repositories_processed'].append(repo_metadata)
                
                # Check if we've met target AFTER processing full repo
                if len(all_tests) >= target_count:
                    print(f"\n Target reached! Collected {len(all_tests)} tests")
                    break
                
            except Exception as e:
                error_msg = f"Failed to process repository {repo['full_name']}: {str(e)}"
                print(f"\n {error_msg}")
                self.metadata['errors_encountered'].append({
                    'timestamp': datetime.now().isoformat(),
                    'error': error_msg,
                    'repository': repo['full_name']
                })
                continue
        
        # Final statistics
        self.metadata['collection_statistics'] = {
            'total_repositories_searched': len(repos),
            'total_repositories_processed': len(self.metadata['repositories_processed']),
            'successful_repositories': len([r for r in self.metadata['repositories_processed'] 
                                           if r.get('clone_success', False)]),
            'total_tests_collected': len(all_tests),
            'function_distribution': function_counts,
            'collection_completed_at': datetime.now().isoformat()
        }
        
        print(f"\n{'='*70}")
        print(f" COLLECTION COMPLETE")
        print(f"{'='*70}")
        print(f"Total tests collected: {len(all_tests)}")
        print(f"Repositories processed: {len(self.metadata['repositories_processed'])}")
        print(f"Functions covered: {len(function_counts)}")
        print(f"\n Top Functions:")
        for func, count in sorted(function_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"   {func}: {count} tests")
        
        return all_tests[:target_count]
    
    def save_collection_metadata(self, output_file=None):
        """Save metadata for reproducibility"""
        if output_file is None:
            output_file = OUTPUT_DIR / 'collection_metadata_v2.json'
        
        self.metadata['system_info'] = {
            'python_version': subprocess.check_output(['python', '--version']).decode().strip(),
            'git_version': subprocess.check_output(['git', '--version']).decode().strip(),
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False)
        
        print(f" Metadata saved: {output_file}")
    
    def save_collected_tests(self, tests, output_file=None):
        """Save tests to CSV"""
        if output_file is None:
            output_file = OUTPUT_DIR / 'collected_tests_v2.csv'
        else:
            output_file = Path(output_file) if isinstance(output_file, str) else output_file
            if not output_file.is_absolute():
                output_file = OUTPUT_DIR / output_file
        
        fieldnames = ['method_name', 'file_path', 'operation_type', 'function_tested',
                     'method_body', 'assertions', 'string_literals', 'integer_literals', 
                     'is_edge_case', 'is_complete']
        
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for test in tests:
                test_copy = test.copy()
                test_copy['assertions'] = '; '.join(str(a) for a in test['assertions'])
                test_copy['string_literals'] = '; '.join(test['string_literals'])
                test_copy['integer_literals'] = '; '.join(test['integer_literals'])
                writer.writerow(test_copy)
        
        print(f" Tests saved: {output_file} ({len(tests)} tests)")
    
    def generate_summary_report(self, tests):
        """Generate comprehensive summary"""
        total_tests = len(tests)
        string_tests = len([t for t in tests if t['operation_type'] == 'string'])
        integer_tests = len([t for t in tests if t['operation_type'] == 'integer'])
        edge_cases = len([t for t in tests if t['is_edge_case']])
        
        function_counts = {}
        for test in tests:
            func = test['function_tested']
            function_counts[func] = function_counts.get(func, 0) + 1
        
        report = f"""# Java Unit Test Collection Summary (Version 2.0 - Improved)

## Overall Statistics
- **Total tests collected**: {total_tests}
- **String operation tests**: {string_tests} ({string_tests/total_tests*100:.1f}%)
- **Integer operation tests**: {integer_tests} ({integer_tests/total_tests*100:.1f}%)
- **Edge case tests**: {edge_cases} ({edge_cases/total_tests*100:.1f}%)
- **Normal scenario tests**: {total_tests - edge_cases} ({(total_tests - edge_cases)/total_tests*100:.1f}%)

## Collection Improvements
-  Processed multiple repositories (not just one)
-  Relaxed filtering to capture more valid tests
-  Expanded function coverage ({len(function_counts)} distinct functions)
-  Improved error handling and continuation logic
-  Targeted high-quality Java libraries

## Repository Statistics
- **Repositories searched**: {self.metadata['collection_statistics']['total_repositories_searched']}
- **Repositories processed**: {self.metadata['collection_statistics']['total_repositories_processed']}
- **Successful clones**: {self.metadata['collection_statistics']['successful_repositories']}

## Function Distribution

### String Functions
"""
        
        # FIXED: Changed from any(k in [...]) to k in [...]
        string_function_list = ['substring', 'indexOf', 'lastIndexOf', 'charAt', 'length', 
                               'trim', 'replace', 'replaceAll', 'replaceFirst', 'split', 
                               'concat', 'join', 'startsWith', 'endsWith', 'contains', 
                               'toUpperCase', 'toLowerCase', 'isEmpty', 'isBlank', 'equals', 
                               'equalsIgnoreCase', 'compareTo', 'format', 'valueOf', 
                               'matches', 'regionMatches']
        
        string_funcs = {k: v for k, v in function_counts.items() if k in string_function_list}
        
        for func, count in sorted(string_funcs.items(), key=lambda x: x[1], reverse=True):
            report += f"- `{func}`: {count} tests\n"
        
        report += f"\n### Integer Functions\n"
        
        # FIXED: Changed from any(k in [...]) to k in [...]
        integer_function_list = ['parseInt', 'valueOf', 'toString', 'compare', 'compareUnsigned',
                                'max', 'min', 'abs', 'addition', 'subtraction', 
                                'multiplication', 'division']
        
        integer_funcs = {k: v for k, v in function_counts.items() if k in integer_function_list}
        
        for func, count in sorted(integer_funcs.items(), key=lambda x: x[1], reverse=True):
            report += f"- `{func}`: {count} tests\n"
        
        report += f"""
## Quality Metrics
- **Completeness**: {len([t for t in tests if t['is_complete']])}/{total_tests} tests are complete
- **Diversity**: {len(function_counts)} distinct functions covered
- **Edge Case Coverage**: {edge_cases/total_tests*100:.1f}%

## Recommendations for Phase 2
1. **Ready for Lean 4 generation** (>20 tests):
"""
        
        ready = {k: v for k, v in function_counts.items() if v >= 20}
        for func, count in sorted(ready.items(), key=lambda x: x[1], reverse=True):
            report += f"   - `{func}`: {count} tests \n"
        
        report += f"\n2. **Need more samples** (<20 tests):\n"
        
        needs_more = {k: v for k, v in function_counts.items() if v < 20}
        for func, count in sorted(needs_more.items(), key=lambda x: x[1], reverse=True):
            report += f"   - `{func}`: {count} tests\n"
        
        summary_file = OUTPUT_DIR / 'collection_summary_v2.md'
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f" Summary saved: {summary_file}")

def main():
    """Main execution with improved collection strategy"""
    
    print(f"""
+===============================================================+
|  Unit Test Collection (Version 2.0 - Improved)               |
|  Generating Formal Specifications From Unit Tests            |
+===============================================================+

 Project Root: {PROJECT_ROOT}
 Output Directory: {OUTPUT_DIR}
 Environment File: {ENV_FILE}
    """)
    
    # Check GitHub token
    github_token = os.getenv('GITHUB_TOKEN')
    if github_token:
        print(" GitHub token found - using authenticated requests")
        print("   Rate limit: 5,000 requests/hour\n")
    else:
        print("  No GitHub token found - using anonymous requests")
        print("   Rate limit: 60 requests/hour (may be insufficient)\n")
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting. Please add GITHUB_TOKEN to .env file")
            return
    
    collector = ImprovedUnitTestCollector(github_token)
    
    # Collect tests
    print("\n" + "="*70)
    print("PHASE 1: TEST COLLECTION")
    print("="*70)
    tests = collector.collect_tests_from_repos(target_count=800)
    
    if len(tests) == 0:
        print("\n ERROR: No tests collected!")
        print("Check errors in collection_metadata_v2.json")
        return
    
    # Save results
    print("\n" + "="*70)
    print("PHASE 2: SAVING RESULTS")
    print("="*70)
    collector.save_collected_tests(tests)
    collector.generate_summary_report(tests)
    collector.save_collection_metadata()
    
    # Group by type
    string_tests = [t for t in tests if t['operation_type'] == 'string']
    integer_tests = [t for t in tests if t['operation_type'] == 'integer']
    
    collector.save_collected_tests(string_tests, 'string_tests_v2.csv')
    collector.save_collected_tests(integer_tests, 'integer_tests_v2.csv')
    
    # Group by function
    function_groups = {}
    for test in tests:
        func = test['function_tested']
        if func not in function_groups:
            function_groups[func] = []
        function_groups[func].append(test)
    
    # Save function-specific files
    for func, func_tests in function_groups.items():
        if len(func_tests) >= 10:
            safe_func_name = func.replace('.', '_')
            collector.save_collected_tests(
                func_tests, 
                f'function_{safe_func_name}_tests.csv'
            )
    
    print("\n" + "="*70)
    print(" COLLECTION COMPLETE!")
    print("="*70)
    print(f"""
 Summary:
   Total tests: {len(tests)}
   String tests: {len(string_tests)}
   Integer tests: {len(integer_tests)}
   Functions covered: {len(function_groups)}
   
 Output Location: {OUTPUT_DIR}

📋 Next Steps:
   1. Review: {OUTPUT_DIR / 'collection_summary_v2.md'}
   2. Check quality of tests in CSV files
   3. Proceed to Phase 2: Specification generation
   4. Focus on functions with 20+ tests for pilot

 Phase 1 Target: 200-300 tests for pilot 
   (You now have {len(tests)} tests - excellent progress!)
    """)

if __name__ == "__main__":
    main()