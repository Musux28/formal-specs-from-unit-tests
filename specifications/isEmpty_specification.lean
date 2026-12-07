namespace StringOps

/--
  Precondition for isEmpty operation.
  Test coverage: empty strings, non-empty strings, whitespace, special characters
  Java behavior: String.isEmpty() checks length == 0 only (not isBlank)
  Edge cases from tests:
  - Empty string "" → true
  - Non-empty string "Hello" → false
  - Whitespace " " → false (NOT trimmed)
  - Special characters "\n", "\t" → false
  - Null handling: N/A (String type is non-nullable in Lean)
-/
def isEmpty_precondition (_s : String) : Prop := True

/--
  Postcondition for isEmpty operation.
  Aligns with test assertions:
  - assertTrue(isEmpty(""))
  - assertFalse(isEmpty("Hello"))
  - assertFalse(isEmpty(" "))
  - assertFalse(isEmpty("\n"))
  - assertFalse(isEmpty("a"))
  - assertFalse(isEmpty("foo"))
  - assertFalse(isEmpty("  foo  "))
  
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