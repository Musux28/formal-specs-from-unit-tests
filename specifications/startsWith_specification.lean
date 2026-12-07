namespace StringOps

/--
  Precondition for startsWith operation.
  Test coverage: empty and non-empty prefixes, case sensitivity
  Edge cases from tests:
  - Empty string "" → true for any prefix
  - Prefix longer than string → false
  - Case-sensitive matching
  - Null handling: N/A (String type is non-nullable in Lean)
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