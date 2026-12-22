# Why the greedy answer can't be far from the best one

The siting step picks k places for new hospitals so that as many people as possible come within 60 minutes. This note
shows that the greedy method (add the best single site, then the next best, and so on) always reaches at least
1 − 1/e ≈ 63.2% of the best possible total, and says what that does and doesn't mean here.

## Setup

- U is the set of populated cells that are more than 60 minutes from every existing hospital. Cell u holds wᵤ ≥ 0 people.
- S₁, …, Sₙ ⊆ U are the candidate sites, written as the cells each one would bring within 60 minutes.
- For a set A of sites, f(A) = Σ wᵤ over the cells u in ⋃_{j∈A} Sⱼ. This is the number of people newly covered.

The problem is to maximise f(A) subject to |A| ≤ k. This is the maximal covering location problem (Church and ReVelle,
1974). People already within 60 minutes stay covered whatever is built, so leaving them out of U shifts the objective by
a constant and doesn't change which sites are best.

As an integer program, with xⱼ = 1 if site j is built and yᵤ = 1 if cell u is covered:

    maximise   Σᵤ wᵤ yᵤ
    subject to yᵤ ≤ Σ_{j : u∈Sⱼ} xⱼ   for every u
               Σⱼ xⱼ ≤ k,   xⱼ ∈ {0, 1},   0 ≤ yᵤ ≤ 1

The yᵤ can stay continuous. Once the xⱼ are whole numbers, the best yᵤ is min(1, number of chosen sites covering u),
which is 0 or 1.

**Grouping cells.** Two cells covered by exactly the same candidates have the same constraint, so they can share one y
with their people added together. The code does this (`group_demand`). It shrinks the program and leaves f unchanged for
every A.

## f is monotone and submodular

Write Δ(j | A) = f(A ∪ {j}) − f(A) for the gain from adding site j to A. The cells added are those in Sⱼ that A doesn't
already cover, so

    Δ(j | A) = Σ wᵤ over u in Sⱼ \ ⋃_{i∈A} Sᵢ.

**Monotone.** The weights are non-negative, so Δ(j | A) ≥ 0. Adding a site never loses anyone.

**Submodular.** Let A ⊆ B. Then ⋃_{i∈A} Sᵢ ⊆ ⋃_{i∈B} Sᵢ, so Sⱼ \ ⋃_{i∈B} Sᵢ ⊆ Sⱼ \ ⋃_{i∈A} Sᵢ. Summing non-negative
weights over a smaller set gives

    Δ(j | B) ≤ Δ(j | A).

A new hospital helps fewer new people the more hospitals there already are. ∎

## The bound

Let O = {o₁, …, o_k} be a best set of k sites, and let Gᵢ be the greedy set after i steps, with G₀ = ∅ and f(∅) = 0.
(If fewer than k sites are useful, pad either set with sites that cover nobody.)

**Step 1: the gap to the optimum is at most k greedy steps.** For any i,

    f(O) ≤ f(O ∪ Gᵢ)                                                    (monotone)
         = f(Gᵢ) + Σ_{m=1..k} Δ(o_m | Gᵢ ∪ {o₁, …, o_{m−1}})            (add the o's one at a time)
         ≤ f(Gᵢ) + Σ_{m=1..k} Δ(o_m | Gᵢ)                               (submodular)
         ≤ f(Gᵢ) + k · (f(G_{i+1}) − f(Gᵢ)).                            (greedy picks the largest gain)

**Step 2: each step closes at least 1/k of the gap.** Let gᵢ = f(O) − f(Gᵢ). Step 1 says gᵢ ≤ k (gᵢ − g_{i+1}), so

    g_{i+1} ≤ (1 − 1/k) gᵢ.

**Step 3: repeat k times.** Since g₀ = f(O),

    f(O) − f(G_k) = g_k ≤ (1 − 1/k)ᵏ f(O) ≤ e⁻¹ f(O),

using 1 − x ≤ e⁻ˣ with x = 1/k. Therefore

    f(G_k) ≥ (1 − (1 − 1/k)ᵏ) f(O) ≥ (1 − 1/e) f(O). ∎

This is the result of Nemhauser, Wolsey and Fisher (1978). The middle expression is the sharper bound for a given k:
1 for k = 1 (greedy is exactly right), 0.704 for k = 3, 0.672 for k = 5 and 0.651 for k = 10.

## What it means here

- The bound applies to **people newly covered**, which is what `data/siting_*.csv` holds. Applied to the total share
  within 60 minutes it would look far better than it is, because most people are covered before anything is built.
- It is a worst case. `python -m access.results` checks greedy against the saved integer-program answers for every k from 1 to
  10, and solves the program again for k = 1, 3, 5 and 10; `notes/methods.md` gives the ratios.
- It compares greedy with the best answer **to this model**. It says nothing about whether the roads, speeds, hospital
  list or candidate sites are right. Those are a much larger source of error: see the uncertainty section of `notes/methods.md`.
- The proof needs only that f is monotone and submodular. Here that follows because each site's cover Sⱼ is fixed in advance: building
  one hospital doesn't change what another can reach. It would fail if one site's value depended on another being built, such
  as a referral pair, or a hospital that only helps once a second site brings a road. Limited beds alone don't break it, as long as
  people are assigned to hospitals in the best possible way.

## References

- Church, R. and ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*
  32, 101–118.
- Nemhauser, G. L., Wolsey, L. A. and Fisher, M. L. (1978). An analysis of approximations for maximizing submodular set
  functions, I. *Mathematical Programming* 14, 265–294.
