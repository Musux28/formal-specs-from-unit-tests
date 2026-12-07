namespace StringOps

/--
  Precondition for indexOf operation with a character.
  Test coverage: character search, start index handling, boundary conditions
  Edge cases from tests:
  - Negative start index (treated as 0)
  - Start index beyond string length (returns -1)
  - Character not in string (returns -1)
  - Character at start, middle, end of string
-/
def indexOfChar_precondition (_s : String) (_c : Char) (_startIdx : Int) : Prop := True

/--
  Postcondition for indexOf operation with a character.
  Test assertions verify: indexOf-based search returning first occurrence index
  Returns -1 if character not found, index if found
  
  Edge cases handled:
  - Negative start index → treated as 0
  - Start index beyond string length → -1
  - Character not in string → -1
  - Character at position 0 → index 0
  - Multiple occurrences → returns first (leftmost) occurrence only
-/
def indexOfChar_postcondition (s : String) (c : Char) (startIdx : Int) (result : Int) : Prop :=
  let start := if startIdx < 0 then 0 else Int.toNat startIdx
  (result = -1 ↔ ∀ i : Nat, i ≥ start ∧ i < s.length → String.Pos.Raw.get s { byteIdx := i } ≠ c) ∧
  (result ≥ 0 → Int.toNat result < s.length ∧ String.Pos.Raw.get s { byteIdx := Int.toNat result } = c ∧
    ∀ j : Nat, j < Int.toNat result ∧ j ≥ start → String.Pos.Raw.get s { byteIdx := j } ≠ c)

/--
  Precondition for indexOf operation with a substring.
  Test coverage: substring search, start index handling, boundary conditions
  Edge cases from tests:
  - Negative start index (treated as 0)
  - Start index beyond string length (returns -1)
  - Substring not in string (returns -1)
  - Substring at start, middle, end of string
  - Empty substring (always returns start index)
-/
def indexOfString_precondition (_s : String) (_substr : String) (_startIdx : Int) : Prop := True

/--
  Postcondition for indexOf operation with a substring.
  Test assertions verify: indexOf-based search returning first occurrence index
  Returns -1 if substring not found, index if found
  
  Edge cases handled:
  - Negative start index → treated as 0
  - Start index beyond string length → -1
  - Substring not in string → -1
  - Substring at position 0 → index 0
  - Multiple occurrences → returns first (leftmost) occurrence only
  - Empty substring → returns start index
-/
def indexOfString_postcondition (s : String) (substr : String) (startIdx : Int) (result : Int) : Prop :=
  let start := if startIdx < 0 then 0 else Int.toNat startIdx
  (result = -1 ↔ ∀ i : Nat, i ≥ start ∧ i + substr.length ≤ s.length → 
    String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + substr.length } ≠ substr) ∧
  (result ≥ 0 → Int.toNat result + substr.length ≤ s.length ∧ 
    String.Pos.Raw.extract s { byteIdx := Int.toNat result } { byteIdx := Int.toNat result + substr.length } = substr ∧
    ∀ j : Nat, j < Int.toNat result ∧ j ≥ start → j + substr.length ≤ s.length → 
      String.Pos.Raw.extract s { byteIdx := j } { byteIdx := j + substr.length } ≠ substr)

structure indexOfChar_spec (s : String) (c : Char) (startIdx : Int) (result : Int) : Prop where
  pre : indexOfChar_precondition s c startIdx
  post : indexOfChar_postcondition s c startIdx result

structure indexOfString_spec (s : String) (substr : String) (startIdx : Int) (result : Int) : Prop where
  pre : indexOfString_precondition s substr startIdx
  post : indexOfString_postcondition s substr startIdx result

end StringOps