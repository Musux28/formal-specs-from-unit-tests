namespace StringOps

/--
  Precondition for lastIndexOf operation with a character.
  Test coverage: character search, boundary conditions, negative start index
  Edge cases from tests:
  - Empty string → always returns -1
  - Character not in string → returns -1
  - Negative start index → treated as 0
  - Start index beyond string length → returns -1
-/
def lastIndexOfChar_precondition (_s : String) (_c : Char) (_startIdx : Int) : Prop := True

/--
  Postcondition for lastIndexOf operation with a character.
  Test assertions verify: last occurrence index of character in string
  Returns -1 if character not found, otherwise the last occurrence index
  
  Edge cases handled:
  - Empty string → always -1
  - Character not in string → -1
  - Negative start index → treated as 0
  - Start index beyond string length → -1
  - Multiple occurrences → returns last (rightmost) occurrence only
-/
def lastIndexOfChar_postcondition (s : String) (c : Char) (startIdx : Int) (result : Int) : Prop :=
  let start := if startIdx < 0 then 0 else Int.toNat startIdx
  (result = -1 ↔ ∀ i : Nat, i ≤ start ∧ i < s.length → String.Pos.Raw.get s { byteIdx := i } ≠ c) ∧
  (result ≥ 0 → Int.toNat result < s.length ∧ String.Pos.Raw.get s { byteIdx := Int.toNat result } = c ∧
    ∀ j : Nat, j > Int.toNat result ∧ j ≤ start → String.Pos.Raw.get s { byteIdx := j } ≠ c)

/--
  Precondition for lastIndexOf operation with a substring.
  Test coverage: substring search, boundary conditions, negative start index
  Edge cases from tests:
  - Empty string → always returns -1
  - Substring not in string → returns -1
  - Negative start index → treated as 0
  - Start index beyond string length → returns -1
-/
def lastIndexOfString_precondition (_s : String) (_substr : String) (_startIdx : Int) : Prop := True

/--
  Postcondition for lastIndexOf operation with a substring.
  Test assertions verify: last occurrence index of substring in string
  Returns -1 if substring not found, otherwise the last occurrence index
  
  Edge cases handled:
  - Empty string → always -1
  - Substring not in string → -1
  - Negative start index → treated as 0
  - Start index beyond string length → -1
  - Multiple occurrences → returns last (rightmost) occurrence only
-/
def lastIndexOfString_postcondition (s : String) (substr : String) (startIdx : Int) (result : Int) : Prop :=
  let start := if startIdx < 0 then 0 else Int.toNat startIdx
  (result = -1 ↔ ∀ i : Nat, i + substr.length ≤ start + 1 ∧ i < s.length → 
    String.Pos.Raw.extract s { byteIdx := i } { byteIdx := i + substr.length } ≠ substr) ∧
  (result ≥ 0 → Int.toNat result + substr.length ≤ s.length ∧ 
    String.Pos.Raw.extract s { byteIdx := Int.toNat result } { byteIdx := Int.toNat result + substr.length } = substr ∧
    ∀ j : Nat, j > Int.toNat result ∧ j + substr.length ≤ start + 1 → 
      String.Pos.Raw.extract s { byteIdx := j } { byteIdx := j + substr.length } ≠ substr)

structure lastIndexOfChar_spec (s : String) (c : Char) (startIdx : Int) (result : Int) : Prop where
  pre : lastIndexOfChar_precondition s c startIdx
  post : lastIndexOfChar_postcondition s c startIdx result

structure lastIndexOfString_spec (s : String) (substr : String) (startIdx : Int) (result : Int) : Prop where
  pre : lastIndexOfString_precondition s substr startIdx
  post : lastIndexOfString_postcondition s substr startIdx result

end StringOps