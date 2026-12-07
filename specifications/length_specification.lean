namespace StrBuilderOps

/--
  Precondition for length operation.
  Test coverage: empty builder, non-empty builder, after clear operation
  Edge cases from tests:
  - Empty builder → length is 0
  - Builder with content → length matches content length
  - After clear operation → length is reset to 0
-/
def length_precondition (_sb : String) : Prop := True

/--
  Postcondition for length operation.
  Aligns with test assertions:
  - assertEquals(0, sb.length()) for empty builder
  - assertEquals(5, sb.length()) after appending "Hello"
  - assertEquals(0, sb.length()) after clear operation
  
  Returns the number of characters in the builder.
  Edge cases explicitly handled:
  - Empty builder → length is 0
  - Non-empty builder → length matches content length
  - After clear operation → length is reset to 0
-/
def length_postcondition (sb : String) (result : Nat) : Prop :=
  result = sb.length

structure length_spec (sb : String) (result : Nat) : Prop where
  pre : length_precondition sb
  post : length_postcondition sb result

end StrBuilderOps