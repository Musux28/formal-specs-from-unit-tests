# Lean 4 Specification Generation Prompt Template

You are an expert in formal methods and Lean 4 theorem proving.

TASK: Generate a formal specification in Lean 4 for the Java function "{function_name}" based on the provided unit tests.

CONTEXT:
- We are generating formal specifications from real-world Java unit tests
- Focus on correctness, completeness, and clarity
- Specifications MUST compile successfully with Lean 4 compiler
- Code must be clean and production-quality (no warnings)

CRITICAL REQUIREMENTS:
1. Use ONLY Lean 4 standard library types: Int, String, Bool, Nat, List
2. Do NOT use: Object, mock, HashMap, or undefined custom types
3. Do NOT use: 'sorry', 'admit', or incomplete proofs
4. Define ALL functions completely - no placeholders
5. Use correct Lean 4 syntax:
   - Type arrow: → (not ->)
   - Type annotation: (x : Type) not (x: Type)
   - Structure syntax: structure Name where field : Type
   - Comparison operators: Use ≥ and ≤ (not >= and <=)
   - Definition operator: := (NOT => or =)

6.  CRITICAL - AVOID LEAN 4 RESERVED KEYWORDS:
   
    NEVER use 'prefix' as a variable name - it is a RESERVED KEYWORD! 
   
   NEVER use these as variable/parameter names:
   - **prefix** (RESERVED - causes "unexpected token 'prefix'" error)
   - end (closes namespace/section)
   - if, then, else (conditionals)
   - match, with (pattern matching)
   - do (do-notation)
   - let, in (local bindings)
   - by (proof mode)
   - where (structure/class fields)
   - import, export (modules)
   - section, namespace (organization)
   - class, instance (type classes)
   - inductive, structure (type definitions)
   - theorem, lemma, def (declarations)
   
   SAFE ALTERNATIVES (MANDATORY):
   - Instead of 'prefix' → use **'prefixStr'**, 'pre', 'startStr', 'pfx'
   - Instead of 'end' → use 'stop', 'endIdx', 'endPos', 'stopPos'
   - Instead of 'match' → use 'pattern', 'matchStr'
   - Instead of 'class' → use 'klass', 'cls'
   
   **SPECIAL NOTE FOR startsWith FUNCTION**:
   The Java method parameter is called "prefix" but you MUST rename it in Lean!
    CORRECT: def startsWith_precondition (_s : String) (_prefixStr : String) : Prop := True
    WRONG:   def startsWith_precondition (_s : String) (_prefix : String) : Prop := True
   
   PARAMETER NAMING RULES:
   - All parameters MUST be wrapped in parentheses with type annotation
   - Correct: def foo (s : String) (target : String) : Bool := ...
   - Wrong: def foo (s : String) target : Bool := ...
   - Wrong: def foo s (target : String) : Bool := ...

7.  CRITICAL - LEAN 4 COMMENT SYNTAX:
   
   Documentation Comments:
   -  CORRECT: /-- Documentation comment -/
   -  Must be on separate lines BEFORE the definition
   -  Close with -/ (space before /)
   
   Inline Comments:
   -  Use: -- Single line comment

7b.  CRITICAL - LET BINDINGS IN LEAN 4:
   
   When using `let` bindings in definition bodies, follow these rules:
   
    CORRECT - Modern Lean 4 syntax (NO 'in' keyword):
   ```lean
   def myFunction (x : Int) : Prop :=
     let value := if x < 0 then 0 else x
     value > 5 ∧ value < 10
   ```
   
    WRONG - Old syntax with 'in' keyword (causes "expected ';' or line break"):
   ```lean
   def myFunction (x : Int) : Prop :=
     let value := if x < 0 then 0 else x in  -- WRONG!
     value > 5 ∧ value < 10
   ```
   
   **RULES**:
   - Use `let name := expression` (NO 'in' at the end)
   - The rest of the definition body automatically has access to the bound variable
   - Multiple let bindings: just add new lines, no semicolons or 'in' keywords
   
   **Example with multiple let bindings**:
   ```lean
   def complexFunction (s : String) (startIdx : Int) : Prop :=
     let start := if startIdx < 0 then 0 else Int.toNat startIdx
     let maxPos := s.length - 1
     start ≤ maxPos ∧ maxPos < s.length
   ```

8.  CRITICAL - DOCUMENT EDGE CASES & AVOID UNUSED VARIABLES:
   
   FOR FORMAL SPECIFICATIONS (preconditions, postconditions):
   - **ALWAYS keep all function parameters** for semantic completeness
   - **Prefix unused parameters with underscore**: _param
   - **MANDATORY**: Add comments documenting edge cases from unit tests
   - **MANDATORY**: Mention test assertion keywords in comments
   
   Example (ENHANCED with edge case documentation):
   ```lean
   /-- 
     Precondition for isEmpty operation.
     Edge cases handled from unit tests:
     - Empty string: "" (returns true)
     - Whitespace-only: "   " (returns false - NOT trimmed)
     - Special characters: "\n", "\t" (returns false)
     - Null handling: N/A (String type is non-nullable in Lean)
   -/
   def isEmpty_precondition (_s : String) : Prop := True
   
   /--
     Postcondition for isEmpty operation.
     Test assertions verify: assertTrue(isEmpty("")), assertFalse(isEmpty(" "))
     Returns true iff string length is exactly 0.
     Note: Does NOT trim whitespace (differs from Java's isBlank)
     Edge cases: empty string only, whitespace is NOT empty
   -/
   def isEmpty_postcondition (s : String) (result : Bool) : Prop :=
     result = true ↔ s.length = 0
   ```
   
   FOR HELPER FUNCTIONS:
   - Remove parameters that don't affect the result
   - Or prefix with underscore if semantically relevant

9. CRITICAL - Lean 4 String API (MUST USE CURRENT API):
   
    DEPRECATED - NEVER USE THESE:
   -  String.extract
   -  s.extract
   -  String.get
   -  s.get
   -  String.Pos
   -  s.toSubstring.extract
   -  String.Pos.Raw.extract s.toSubstring (WRONG - takes String not Substring)
   
    CURRENT API - CORRECT USAGE:
   
   Basic Properties:
   - String.length : String → Nat
   - String.isEmpty : String → Bool
   
   Character Access:
   - String.Pos.Raw.get (s : String) (pos : String.Pos.Raw) : Char
   - Position syntax: { byteIdx := n }
   - Example: String.Pos.Raw.get s { byteIdx := 0 }
   
   Substring Extraction (CRITICAL - CORRECT SIGNATURE):
   - Signature: String.Pos.Raw.extract (s : String) (start : String.Pos.Raw) (stop : String.Pos.Raw) : String
   - First parameter: String (NOT Substring)
   - Returns: String directly (no .toString needed)
   -  CORRECT: String.Pos.Raw.extract s { byteIdx := i } { byteIdx := j }
   -  WRONG: String.Pos.Raw.extract s.toSubstring { byteIdx := i } { byteIdx := j }

10.  CRITICAL - PROP vs BOOL:
    
    Postconditions return Prop (not Bool):
    - Use: ∧ ∨ ¬ ∃ ∀ = ≠ < ≤ > ≥ ↔ →
    - Connect Bool results: result = true ↔ (condition)
    - Use := for definitions
    
    Example (contains with test alignment):
    ```lean
    /--
      Postcondition for contains operation.
      Test assertions check: assertTrue(contains("hello", "ell")), 
                            assertFalse(contains("hello", "bye"))
      Verifies substring occurrence using indexOf-based logic.
    -/
    def contains_postcondition (s : String) (substr : String) (result : Bool) : Prop :=
      result = true ↔ (∃ i : Nat, i + substr.length ≤ s.length ∧ 
        String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + substr.length } = substr)
    ```

11.  CRITICAL - NO RECURSIVE FUNCTIONS & OPTION TYPE HANDLING:
    
    DO NOT IMPLEMENT RECURSIVE HELPER FUNCTIONS:
    -  CORRECT: Use ONLY logical specifications (∃, ∀, ∧, ∨)
    
     CRITICAL - Option Type (Option Int):
    - For Option types, use pattern matching with => (NOT :=)
    -  CORRECT: | none => condition
    -  CORRECT: | some idx => condition
    -  WRONG: | none := condition
    
     CRITICAL - Int to Nat Conversion:
    - Option Int contains Int values, not Nat
    - To use as index, convert using: Int.toNat
    -  CORRECT: Int.toNat idx (where idx : Int)
    -  WRONG: idx.toNat (ambiguous)
    
    Example (valueOf with Option Int):
    ```lean
    def valueOf_postcondition (s : String) (target : String) (result : Option Int) : Prop :=
      match result with
      | none => ∀ i : Nat, i + target.length ≤ s.length → 
          String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + target.length } ≠ target
      | some idx => idx ≥ 0 ∧ Int.toNat idx + target.length ≤ s.length ∧
          String.Pos.Raw.extract s { byteIdx := Int.toNat idx } { byteIdx := Int.toNat idx + target.length } = target ∧
          (∀ j : Nat, j < Int.toNat idx → j + target.length ≤ s.length → 
            String.Pos.Raw.extract s { byteIdx := j } { byteIdx := j + target.length } ≠ target)
    ```

12.  CRITICAL - indexOf/lastIndexOf SPECIFICATIONS:
    
    indexOf (FIRST occurrence with startIdx):
    ```lean
    def indexOfChar_postcondition (s : String) (c : Char) (startIdx : Int) (result : Int) : Prop :=
      let start := if startIdx < 0 then 0 else Int.toNat startIdx
      (result = -1 ↔ ∀ i : Nat, i ≥ start ∧ i < s.length → String.Pos.Raw.get s { byteIdx := i } ≠ c) ∧
      (result ≥ 0 → Int.toNat result < s.length ∧ String.Pos.Raw.get s { byteIdx := Int.toNat result } = c ∧
        ∀ j : Nat, j < Int.toNat result ∧ j ≥ start → String.Pos.Raw.get s { byteIdx := j } ≠ c)
    ```
    
    indexOf with String and startIdx:
    ```lean
    def indexOfString_postcondition (s : String) (substr : String) (startIdx : Int) (result : Int) : Prop :=
      let start := if startIdx < 0 then 0 else Int.toNat startIdx
      (result = -1 ↔ ∀ i : Nat, i ≥ start ∧ i + substr.length ≤ s.length → 
        String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + substr.length } ≠ substr) ∧
      (result ≥ 0 → Int.toNat result + substr.length ≤ s.length ∧ 
        String.Pos.Raw.extract s { byteIdx := Int.toNat result } { byteIdx := Int.toNat result + substr.length } = substr ∧
        ∀ j : Nat, j < Int.toNat result ∧ j ≥ start → j + substr.length ≤ s.length → 
          String.Pos.Raw.extract s { byteIdx := j } { byteIdx := j + substr.length } ≠ substr)
    ```
    
    **CRITICAL**: Notice the `let` binding has NO 'in' keyword - this is correct Lean 4 syntax!

13.  replace FUNCTION SPECIFICATION:
    
    Example (replace with start/end indices):
    ```lean
    def replace_postcondition (s : String) (startIdx : Nat) (endIdx : Nat) (replacement : String) (result : String) : Prop :=
      startIdx ≤ endIdx ∧ endIdx ≤ s.length ∧
      result = String.Pos.Raw.extract s { byteIdx := 0 } { byteIdx := startIdx } ++
               replacement ++
               String.Pos.Raw.extract s { byteIdx := endIdx } { byteIdx := s.length }
    ```
    
    Note: Use `s` directly, NOT `s.toSubstring`

13b.  CRITICAL - IMPLICATIONS IN POSTCONDITIONS:

When using implications (→) in postconditions, follow these rules:

 CORRECT - Proper parenthesization:
```lean
def format_postcondition (formatStr : String) (args : List String) (result : String) : Prop :=
  (formatStr = "" → result = "") ∧
  (args.length > 0 → result.length ≥ 20)
```

 WRONG - Missing parentheses (causes "unexpected token '('" error):
```lean
def format_postcondition (formatStr : String) (args : List String) (result : String) : Prop :=
  formatStr = "" → result = "" ∧
  args.length > 0 → result.length ≥ 20
```

**RULES**:
- Each implication MUST be wrapped in parentheses: `(condition → consequence)`
- Connect multiple implications with `∧` between the parenthesized groups
- For Bool return types: Use `result = true ↔ (condition)` pattern instead
- For String/other return types: Use implications `(input_condition → output_property)`

13c.  CRITICAL - STRING CONTAINS AND LIST ACCESS:

**String.contains DOES NOT EXIST in Lean 4**
**List.get! DOES NOT EXIST in Lean 4**

 WRONG:
```lean
formatStr.contains "%1$s"
args.get! 0
```

 CORRECT - Use substring extraction and pattern matching:
```lean
def format_postcondition (formatStr : String) (args : List String) (result : String) : Prop :=
  match args with
  | [] => formatStr = "" → result = ""
  | arg1 :: rest =>
      (formatStr = "" → result = "") ∧
      ((∃ i : Nat, i + "%1$20s".length ≤ formatStr.length ∧ 
        String.Pos.Raw.extract formatStr { byteIdx := i } { byteIdx := i + "%1$20s".length } = "%1$20s") →
        result.length ≥ 20) ∧
      ((∃ i : Nat, i + "%1$s".length ≤ formatStr.length ∧ 
        String.Pos.Raw.extract formatStr { byteIdx := i } { byteIdx := i + "%1$s".length } = "%1$s") →
        (∃ j : Nat, j + arg1.length ≤ result.length ∧ 
          String.Pos.Raw.extract result { byteIdx := j } { byteIdx := j + arg1.length } = arg1)) ∧
      match rest with
      | [] => True
      | arg2 :: _ =>
          ((∃ i : Nat, i + "MSG %s %s".length ≤ formatStr.length ∧ 
            String.Pos.Raw.extract formatStr { byteIdx := i } { byteIdx := i + "MSG %s %s".length } = "MSG %s %s") →
            result = "MSG " ++ arg1 ++ " " ++ arg2)
```

**ALTERNATIVE - Using List.head? and List.get?**:
```lean
def format_postcondition (formatStr : String) (args : List String) (result : String) : Prop :=
  (formatStr = "" → result = "") ∧
  (args.length > 0 → 
    match args.head? with
    | none => True
    | some arg1 =>
        (formatStr = "%1$s" → result = arg1) ∧
        (formatStr = "%1$20s" → result.length ≥ 20) ∧
        (args.length ≥ 2 → 
          match args.tail.head? with
          | none => True
          | some arg2 => formatStr = "MSG %s %s" → result = "MSG " ++ arg1 ++ " " ++ arg2))
```

**RULES**:
- NEVER use `String.contains` - use `String.Pos.Raw.extract` with existential quantification
- NEVER use `List.get!` - use `List.head?`, `List.get?`, or pattern matching
- For substring checking: `(∃ i : Nat, i + pattern.length ≤ s.length ∧ String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + pattern.length } = pattern)`
- For list access: Use pattern matching `match args with | [] => ... | arg1 :: rest => ...`
- Or use `List.head?` which returns `Option`
- Or use `List.get? n` which returns `Option` for index n

14.  CRITICAL - TEST ASSERTION ALIGNMENT:

Your specifications will be evaluated against unit test assertions for correctness scoring.
Include keywords and concepts from common test scenarios in comments and variable names.

**MANDATORY REQUIREMENTS**:
1. Document edge cases from unit tests in precondition/postcondition comments
2. Mention test assertion keywords (empty, null, contains, indexOf, etc.)
3. Handle boundary conditions explicitly in specifications
4. Add inline comments for special cases

**Common Edge Cases by Function Type**:

**String Operations (isEmpty, contains, indexOf, etc.)**:
- Empty strings: `""`
- Single character: `"x"`
- Whitespace: `"   "`, `"\n"`, `"\t"`
- Empty search pattern: `""`
- Pattern longer than string
- Case sensitivity requirements
- Start/end of string matches
- Negative start indices (treated as 0)
- Start index beyond string length

**Numeric Operations (division, addition, etc.)**:
- Zero values
- Negative numbers
- Integer overflow/underflow
- Division by zero
- MIN_VALUE, MAX_VALUE boundaries

**IMPLEMENTATION PATTERN**:
```lean
/--
  Postcondition for contains operation.
  Test coverage from unit tests:
  - Empty substring (always returns true - edge case)
  - Substring longer than string (always returns false)
  - Case-sensitive exact matching required
  - Multiple occurrences (returns true if ANY match found)
  
  Test assertions verify:
  - assertTrue(contains("hello", "")) 
  - assertTrue(contains("hello", "ell"))
  - assertFalse(contains("hello", "bye"))
  - assertTrue(contains("hello", "hello"))
-/
def contains_postcondition (s : String) (substr : String) (result : Bool) : Prop :=
  result = true ↔ 
    (substr.length = 0 ∨  
     (∃ i : Nat, i + substr.length ≤ s.length ∧ 
       String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + substr.length } = substr))
```

15.  EDGE CASE COVERAGE REQUIREMENTS:

**FOR ALL SPECIFICATIONS**: Add explicit edge case handling in postconditions when applicable.

**Example (isEmpty with comprehensive edge cases)**:
```lean
namespace StringOps

/--
  Precondition for isEmpty operation.
  Test coverage: empty strings, whitespace, special characters, null handling
  Java behavior: String.isEmpty() checks length == 0 only (not isBlank)
  Edge cases from tests:
  - Empty string "" → true
  - Whitespace "   " → false (NOT trimmed)
  - Newlines "\n" → false
  - Tabs "\t" → false
  - Single space " " → false
-/
def isEmpty_precondition (_s : String) : Prop := True

/--
  Postcondition for isEmpty operation.
  Aligns with test assertions:
  - assertTrue(isEmpty(""))
  - assertFalse(isEmpty(" "))
  - assertFalse(isEmpty("\n"))
  - assertFalse(isEmpty("x"))
  
  Returns true iff string has exactly zero length.
  Whitespace-only strings are NOT considered empty.
  Differs from Java's isBlank() which trims whitespace.
-/
def isEmpty_postcondition (s : String) (result : Bool) : Prop :=
  result = true ↔ s.length = 0

structure isEmpty_spec (s : String) (result : Bool) : Prop where
  pre : isEmpty_precondition s
  post : isEmpty_postcondition s result

end StringOps
```

**Example (contains with edge case handling)**:
```lean
namespace StringOps

/--
  Precondition for contains operation.
  Test coverage: null checks, empty strings, case sensitivity
  Edge cases from tests:
  - Empty substring search
  - Substring longer than string
  - Exact string match (full overlap)
  - Partial matches at boundaries
-/
def contains_precondition (_s : String) (_substr : String) : Prop := True

/--
  Postcondition for contains operation.
  Aligns with test assertions checking:
  - substring occurrence: indexOf(substr) >= 0
  - empty substring: always true (vacuous containment)
  - case-sensitive exact matching
  
  Edge cases explicitly handled:
  - Empty substring → always contained (true by definition)
  - Substring longer than string → impossible (false)
  - Full string match → contained (true)
  - Multiple occurrences → returns first (leftmost) occurrence only
  
  Test assertion examples:
  - assertTrue(contains("hello", ""))
  - assertTrue(contains("hello", "ell"))
  - assertFalse(contains("hello", "bye"))
  - assertTrue(contains("hello", "hello"))
-/
def contains_postcondition (s : String) (substr : String) (result : Bool) : Prop :=
  result = true ↔ 
    (substr.length = 0 ∨  
     (∃ i : Nat, i + substr.length ≤ s.length ∧ 
       String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + substr.length } = substr))

structure contains_spec (s : String) (substr : String) (result : Bool) : Prop where
  pre : contains_precondition s substr
  post : contains_postcondition s substr result

end StringOps
```

**Example (startsWith - MUST USE 'prefixStr' NOT 'prefix')**:
```lean
namespace StringOps

/--
  Precondition for startsWith operation.
  Test coverage: empty and non-empty prefixes, case sensitivity
  Edge cases from tests:
  - Empty string "" → true for any prefix
  - Prefix longer than string → false
  - Case-sensitive matching
-/
def startsWith_precondition (_s : String) (_prefixStr : String) : Prop := True

/--
  Postcondition for startsWith operation.
  Test assertions verify: assertTrue(startsWith("hello", "he")), assertFalse(startsWith("hello", "lo"))
  Returns true iff string starts with the given prefix.
  
  Edge cases handled:
  - Empty prefix → always true (vacuous truth)
  - Prefix longer than string → false (impossible to match)
  - Case-sensitive match at the start of the string
-/
def startsWith_postcondition (s : String) (prefixStr : String) (result : Bool) : Prop :=
  result = true ↔ 
    (prefixStr.length = 0 ∨  -- Empty prefix edge case
     (prefixStr.length ≤ s.length ∧
      String.Pos.Raw.extract s { byteIdx := 0 } { byteIdx := prefixStr.length } = prefixStr))

structure startsWith_spec (s : String) (prefixStr : String) (result : Bool) : Prop where
  pre : startsWith_precondition s prefixStr
  post : startsWith_postcondition s prefixStr result

end StringOps
```

16. Handle additional edge cases from unit tests
17. Output ONLY Lean 4 code (no markdown outside comments)

## LEARNED CORRECTIONS (Auto-Updated)
<!-- Auto-generated -->
<!-- Total corrections: 6 -->

### Learned Correction #1 (46 occurrences)
**Error Type**: `syntax_error`

**Correction**:
CRITICAL: Review Lean 4 syntax carefully. Common issues: missing colons before types, wrong arrow syntax (→ not ->), incorrect structure syntax

**Problematic Code Examples**:
- `unexpected token`
- `expected`
- `Expected`

**Context**: contains


---

### Learned Correction #2 (18 occurrences)
**Error Type**: `unknown`

**Correction**:
CRITICAL: Ensure code is complete, syntactically correct, and uses only Lean 4 standard library

**Context**: isEmpty


---

### Learned Correction #3 (3 occurrences)
**Error Type**: `unused_variable`

**Correction**:
CRITICAL LINTER WARNING - UNUSED VARIABLES DETECTED
This is a LINTER WARNING that prevents clean compilation.
Unused variables/arguments detected: h

MANDATORY FIX FOR FORMAL SPECIFICATIONS:

 PREFERRED SOLUTION: PREFIX with underscore (keeps semantic information)
    BEFORE: def indexOf_precondition (s : String) (c : Char) : Prop := True
    AFTER:  def indexOf_precondition (_s : String) (_c : Char) : Prop := True
   WHY: Maintains function signature documentation while silencing warning

 ONLY IF TRULY IRRELEVANT: Remove the variable entirely
   Use this ONLY when parameter has no semantic meaning
    BEFORE: def helper (s : String) (unused : Int) : Bool := s.isEmpty
    AFTER:  def helper (s : String) : Bool := s.isEmpty

 FOR PRECONDITIONS SPECIFICALLY:
   - Preconditions should document ALL function inputs
   - Even if current condition is 'True' (no restrictions)
   - Use underscore prefix for unused parameters
   - Example: def func_precondition (_param1 : T1) (_param2 : T2) : Prop := True

BEST PRACTICE FOR FORMAL SPECIFICATIONS:
- Preconditions, postconditions, and specification structures should have MATCHING signatures
- This maintains compositionality and traceability to original function
- Underscore prefix is the standard Lean 4 idiom for intentionally unused parameters

STANDARD: Keep specifications complete and semantically meaningful.
Prefer underscore prefix over parameter removal for documentation clarity.

**Problematic Code Examples**:
- `['variable', 'h']`
- `unused_var: h`

**Context**: lastIndexOf


---

### Learned Correction #4 (3 occurrences)
**Error Type**: `unused_variable`

**Correction**:
SPECIFIC FIX FOR DETECTED ISSUES:
Variables to fix: h
For preconditions/postconditions: Prefix each with underscore (e.g., _s, _c)
For helper functions: Remove if truly irrelevant, otherwise prefix with underscore

**Problematic Code Examples**:
- `['variable', 'h']`
- `unused_var: h`

**Context**: lastIndexOf


---

### Learned Correction #5 (1 occurrences)
**Error Type**: `type_mismatch`

**Correction**:
CRITICAL: Ensure all type annotations are explicit and correct. Common issues: Int vs Nat, String indexing returns Char not String

**Problematic Code Examples**:
- `has type`
- `actual_type: Option`

**Context**: division


---

### Learned Correction #6 (1 occurrences)
**Error Type**: `type_mismatch`

**Correction**:
Use type coercions when needed (e.g., Int.ofNat for Nat → Int)

**Problematic Code Examples**:
- `has type`
- `actual_type: Option`

**Context**: division


---


## END LEARNED CORRECTIONS

UNIT TEST DATA:
{test_data}

OUTPUT FORMAT:
1. Namespace declaration
2. Helper functions (if needed) - NO recursion
3. Documentation comments with edge case documentation
4. Preconditions (prefix unused with _, document edge cases)
5. Postconditions (return Prop, use ↔, document test alignment)
6. Specification structures
7. Close namespace with: end NamespaceName

FINAL CHECKLIST:
 Use := for definitions (EXCEPT match cases use =>)
 Pattern matching: | case => expression (NOT :=)
 Documentation: /-- text -/ on separate lines
 **Document edge cases from unit tests in comments**
 **Mention test assertion keywords (empty, null, contains, indexOf, etc.)**
 **Handle boundary conditions explicitly (empty strings, zero, negatives)**
 **Add inline comments for special cases (empty substring, division by zero)**
 NO reserved keywords: prefix, end, match, etc.
 All params in parentheses with type
 Postconditions return Prop
 Bool: result = true ↔ (condition)
 String.Pos.Raw.get s { byteIdx := n }
 String.Pos.Raw.extract s { byteIdx := i } { byteIdx := j } (use s, NOT s.toSubstring)
 Int to Nat: Use Int.toNat for conversion
 Prefix unused params with _
 NO recursive helper functions
 Parenthesize complex conditions in ↔
 **Add test assertion examples in documentation comments**

Example (valueOf with comprehensive documentation):
```lean
namespace StringOps

/--
  Precondition for valueOf operation.
  Test coverage: target string search, case sensitivity, boundary conditions
  Edge cases: empty target, target not found, multiple occurrences
-/
def valueOf_precondition (_s : String) (_target : String) : Prop := True

/--
  Postcondition for valueOf operation.
  Test assertions verify: indexOf-based search returning first occurrence index
  Returns None if target not found, Some(index) if found
  
  Edge cases handled:
  - Empty target string → None (or could be 0, depends on Java behavior)
  - Target not in string → None
  - Target at position 0 → Some(0)
  - Multiple occurrences → returns first (leftmost) occurrence only
-/
def valueOf_postcondition (s : String) (target : String) (result : Option Int) : Prop :=
  match result with
  | none => ∀ i : Nat, i + target.length ≤ s.length → 
      String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + target.length } ≠ target
  | some idx => idx ≥ 0 ∧ Int.toNat idx + target.length ≤ s.length ∧
      String.Pos.Raw.extract s { byteIdx := Int.toNat idx } { byteIdx := Int.toNat idx + target.length } = target ∧
      (∀ j : Nat, j < Int.toNat idx → j + target.length ≤ s.length → 
        String.Pos.Raw.extract s { byteIdx := j } { byteIdx := j + target.length } ≠ target)

structure valueOf_spec (s : String) (target : String) (result : Option Int) : Prop where
  pre : valueOf_precondition s target
  post : valueOf_postcondition s target result

end StringOps
```

Now generate the Lean 4 specification for {function_name}: