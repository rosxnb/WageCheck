# WageCheck

Checks offer letters and pay records against US federal, Texas and California minimum wage law.

- Give the reason for each decision where the decision is made.
- Never fill in `reviewed_by` in the rate table. It records that a person read the source.
- Every rate or legal rule needs a primary source. Say so when one could not be opened.
- The LLM extracts facts. It never decides a verdict or does arithmetic.
- Money is `Decimal`, never `float`. `None` means unknown, never zero or false.
