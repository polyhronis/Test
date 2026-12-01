/-
  Constrained-Bit-SAT: a known solution does not make choosing another
  first bit easy.

  Formalization of the reduction in `constrained-bit.tex`.
  Plain Lean 4, no Mathlib.

  STATUS: DRAFT, NOT YET CHECKED BY LEAN. No Lean toolchain was available
  when this was written, so the file may contain errors. Do not treat it as
  machine-checked until `lean ConstrainedBit.lean` succeeds.

  What is formalized:
  * `reduce H` is a 3-CNF formula (by construction: a list of 3-literal
    clauses) with exactly `2 * H.length` clauses.
  * `w_sat`: the fixed assignment `w` (g = 1, everything else 0) satisfies
    `reduce H` for every `H`.
  * `reduce_correct`: `reduce H` has a satisfying assignment with g = 0
    if and only if `H` is satisfiable.

  What is NOT formalized (argued on paper only):
  * that `reduce` runs in polynomial time, and membership in NP.

  Variable layout in `reduce H`:
    g      ↦ variable 0
    x_v    ↦ variable 2v+1   (original variables, shifted to odd numbers)
    z_i    ↦ variable 2i+2   (one fresh variable per clause)
-/

namespace ConstrainedBit

/-- A literal: a variable index and a polarity (`true` = positive). -/
structure Lit where
  var : Nat
  pos : Bool

/-- Value of a literal under an assignment. -/
def Lit.eval (σ : Nat → Bool) (l : Lit) : Bool :=
  cond l.pos (σ l.var) (!(σ l.var))

/-- A clause with exactly three literals. -/
structure Clause3 where
  l1 : Lit
  l2 : Lit
  l3 : Lit

def Clause3.Sat (σ : Nat → Bool) (k : Clause3) : Prop :=
  k.l1.eval σ = true ∨ k.l2.eval σ = true ∨ k.l3.eval σ = true

/-- `σ` satisfies every clause of a 3-CNF formula. -/
def Sat (σ : Nat → Bool) : List Clause3 → Prop
  | [] => True
  | k :: ks => k.Sat σ ∧ Sat σ ks

theorem sat_append (σ : Nat → Bool) :
    ∀ f g : List Clause3, Sat σ (f ++ g) ↔ Sat σ f ∧ Sat σ g
  | [], g => by simp [Sat]
  | k :: f, g => by simp [Sat, sat_append σ f g, and_assoc]

/-! ### The reduction -/

def gVar : Nat := 0
def zVar (i : Nat) : Nat := 2 * i + 2
def Lit.shift (l : Lit) : Lit := ⟨2 * l.var + 1, l.pos⟩

theorem eval_shift (σ : Nat → Bool) (l : Lit) :
    l.shift.eval σ = l.eval (fun v => σ (2 * v + 1)) := rfl

/-- The two clauses `(g ∨ a ∨ zᵢ) ∧ (¬zᵢ ∨ b ∨ c)` for clause `k = (a ∨ b ∨ c)`. -/
def gadget (i : Nat) (k : Clause3) : List Clause3 :=
  [⟨⟨gVar, true⟩, k.l1.shift, ⟨zVar i, true⟩⟩,
   ⟨⟨zVar i, false⟩, k.l2.shift, k.l3.shift⟩]

def reduceAux : Nat → List Clause3 → List Clause3
  | _, [] => []
  | i, k :: ks => gadget i k ++ reduceAux (i + 1) ks

def reduce (H : List Clause3) : List Clause3 := reduceAux 0 H

theorem length_reduceAux : ∀ (i : Nat) (H : List Clause3),
    (reduceAux i H).length = 2 * H.length
  | _, [] => rfl
  | i, k :: ks => by
    simp [reduceAux, gadget, length_reduceAux (i + 1) ks]
    omega

theorem length_reduce (H : List Clause3) : (reduce H).length = 2 * H.length :=
  length_reduceAux 0 H

theorem sat_gadget (σ : Nat → Bool) (i : Nat) (k : Clause3) :
    Sat σ (gadget i k) ↔
      (σ gVar = true ∨ k.l1.shift.eval σ = true ∨ σ (zVar i) = true) ∧
      ((!σ (zVar i)) = true ∨ k.l2.shift.eval σ = true ∨ k.l3.shift.eval σ = true) :=
  ⟨fun ⟨h1, h2, _⟩ => ⟨h1, h2⟩, fun ⟨h1, h2⟩ => ⟨h1, h2, trivial⟩⟩

/-! ### Part 1: a satisfying assignment is available for free -/

/-- g = 1, every other variable = 0. -/
def w (v : Nat) : Bool := v == 0

theorem w_sat_aux : ∀ (i : Nat) (H : List Clause3), Sat w (reduceAux i H)
  | _, [] => trivial
  | i, k :: ks => by
    rw [reduceAux, sat_append, sat_gadget]
    refine ⟨⟨Or.inl rfl, Or.inl ?_⟩, w_sat_aux (i + 1) ks⟩
    have h : (2 * i + 2 == 0) = false := by
      cases h' : (2 * i + 2 == 0)
      · rfl
      · have := Nat.eq_of_beq_eq_true h'; omega
    simp [w, zVar, h]

theorem w_sat (H : List Clause3) : Sat w (reduce H) := w_sat_aux 0 H

theorem w_g : w gVar = true := rfl

/-! ### Part 2: fixing g = 0 recovers H -/

/-- The gadget lemma, in the direction "gadget satisfied with g = 0 ⇒ a ∨ b ∨ c". -/
theorem gadget_elim {g a z b c : Bool} (hg : g = false)
    (h1 : g = true ∨ a = true ∨ z = true)
    (h2 : (!z) = true ∨ b = true ∨ c = true) :
    a = true ∨ b = true ∨ c = true := by
  revert hg h1 h2
  cases g <;> cases a <;> cases z <;> cases b <;> cases c <;> decide

/-- The gadget lemma, other direction: with z := ¬a, both clauses hold. -/
theorem gadget_intro {a b c : Bool} (h : a = true ∨ b = true ∨ c = true) :
    (false = true ∨ a = true ∨ (!a) = true) ∧
    ((!(!a)) = true ∨ b = true ∨ c = true) := by
  revert h
  cases a <;> cases b <;> cases c <;> decide

theorem fwd : ∀ (i : Nat) (H : List Clause3) (σ : Nat → Bool),
    σ gVar = false → Sat σ (reduceAux i H) → Sat (fun v => σ (2 * v + 1)) H
  | _, [], _, _, _ => trivial
  | i, k :: ks, σ, h0, h => by
    rw [reduceAux, sat_append, sat_gadget] at h
    obtain ⟨⟨h1, h2⟩, ht⟩ := h
    simp only [eval_shift] at h1 h2
    exact ⟨gadget_elim h0 h1 h2, fwd (i + 1) ks σ h0 ht⟩

/-- Values for the z-variables: zᵢ := ¬(first literal of clause i). -/
def zval (x : Nat → Bool) : List Clause3 → Nat → Bool
  | [], _ => false
  | k :: _, 0 => !(k.l1.eval x)
  | _ :: ks, m + 1 => zval x ks m

theorem bwd : ∀ (i : Nat) (H : List Clause3) (x σ : Nat → Bool),
    Sat x H →
    (∀ v, σ (2 * v + 1) = x v) →
    (∀ j, σ (zVar (i + j)) = zval x H j) →
    σ gVar = false →
    Sat σ (reduceAux i H)
  | _, [], _, _, _, _, _, _ => trivial
  | i, k :: ks, x, σ, hH, hx, hz, h0 => by
    obtain ⟨hk, hks⟩ := hH
    have hσx : (fun v => σ (2 * v + 1)) = x := funext hx
    have hzi : σ (zVar i) = !(k.l1.eval x) := hz 0
    rw [reduceAux, sat_append, sat_gadget]
    refine ⟨?_, bwd (i + 1) ks x σ hks hx ?_ h0⟩
    · simp only [eval_shift, hσx, hzi, h0]
      exact gadget_intro hk
    · intro j
      have := hz (j + 1)
      rw [show i + (j + 1) = i + 1 + j by omega] at this
      exact this

/-- The assignment built from a solution `x` of `H`. -/
def assign (x : Nat → Bool) (H : List Clause3) (v : Nat) : Bool :=
  if v = 0 then false
  else if v % 2 = 1 then x (v / 2)
  else zval x H (v / 2 - 1)

theorem assign_g (x : Nat → Bool) (H : List Clause3) : assign x H gVar = false := by
  simp [assign, gVar]

theorem assign_x (x : Nat → Bool) (H : List Clause3) (v : Nat) :
    assign x H (2 * v + 1) = x v := by
  have h1 : ¬(2 * v + 1 = 0) := by omega
  have h2 : (2 * v + 1) % 2 = 1 := by omega
  have h3 : (2 * v + 1) / 2 = v := by omega
  rw [assign, if_neg h1, if_pos h2, h3]

theorem assign_z (x : Nat → Bool) (H : List Clause3) (j : Nat) :
    assign x H (zVar j) = zval x H j := by
  have h1 : ¬(2 * j + 2 = 0) := by omega
  have h2 : ¬((2 * j + 2) % 2 = 1) := by omega
  have h3 : (2 * j + 2) / 2 - 1 = j := by omega
  rw [zVar, assign, if_neg h1, if_neg h2, h3]

/-- **Main theorem.** `reduce H` has a solution with g = 0 iff `H` is satisfiable. -/
theorem reduce_correct (H : List Clause3) :
    (∃ σ : Nat → Bool, σ gVar = false ∧ Sat σ (reduce H)) ↔
    ∃ x : Nat → Bool, Sat x H := by
  constructor
  · rintro ⟨σ, h0, h⟩
    exact ⟨_, fwd 0 H σ h0 h⟩
  · rintro ⟨x, hx⟩
    refine ⟨assign x H, assign_g x H, bwd 0 H x (assign x H) hx (assign_x x H) ?_ (assign_g x H)⟩
    intro j
    rw [Nat.zero_add]
    exact assign_z x H j

/-- Everything together: a solution with g = 1 is always given, yet deciding
    whether one with g = 0 exists is exactly deciding satisfiability of `H`. -/
theorem constrained_bit (H : List Clause3) :
    w gVar = true ∧ Sat w (reduce H) ∧
    (reduce H).length = 2 * H.length ∧
    ((∃ σ : Nat → Bool, σ gVar = false ∧ Sat σ (reduce H)) ↔ ∃ x : Nat → Bool, Sat x H) :=
  ⟨w_g, w_sat H, length_reduce H, reduce_correct H⟩

end ConstrainedBit
