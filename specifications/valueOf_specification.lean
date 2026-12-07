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