December 2026 rewrite and verification of Static DB cards (cards tab only; syllabus_base.json not touched).

- 208 cards in 42 micro-topics rewritten without a word cap (cards at 30+ words, cards citing 2024+ events, all judgment, committee and data cards).
- Verifier output per batch: v_<batch>.jsonl (pilot, b2, B3 to B10 first pass; R1 and R2 second pass on corrected cards). Tier 1 sources only; Tier 2 search failed with proxy errors.
- still_unverified.json lists the cards that stayed unverified after the checks (no Tier 1 source found).
- Measured cost: about 9k tokens per card in batches of 18 to 26 cards (pilot with 7 cards: 16k).
