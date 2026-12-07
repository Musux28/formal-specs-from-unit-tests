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
  - substring occurrence: indexOf(substr) ≥ 0
  - empty substring: always true (vacuous containment)
  - case-sensitive exact matching
  
  Edge cases explicitly handled:
  - Empty substring → always contained (true by definition)
  - Substring longer than string → impossible (false)
  - Full string match → contained (true)
  - Multiple occurrences → returns true (any occurrence suffices)
  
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