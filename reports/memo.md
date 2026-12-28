# E-mail experiment: is the men's e-mail worth sending?

**Data.** 64,000 customers from Kevin Hillstrom's MineThatData e-mail challenge, randomised into three arms by the original study in 2008. This is an analysis of someone else's experiment, not a test I ran.

**Result.** The men's e-mail lifted the visit rate from 10.62% to 18.28%: +7.66%, 95% CI +7.00% to +8.32%, z = 22.486, p = < 0.0001. That is +72.1% relative.

**Recommendation.** Send it to the full list. The visit lift is clear (p = < 0.0001) and the conversion difference is +0.681% (p = < 0.0001): it converts too, so the extra visits did turn into purchases.

## What would change the answer

- **Power.** With 21,307 per arm the study had 94% power to detect a 10% relative lift; that lift needed 13,794 per arm. Effects smaller than that are inside the noise, so the conversion result reads as 'not shown', not 'no effect'.
- **Randomisation held.** Sample ratio check chi-square 0.203 (p = 0.9037); 6 of 6 covariates pass the balance test. A failed balance check would invalidate the comparison outright.
- **Segments.** All 19 cuts survive Benjamini-Hochberg at 0.05, so none of them needs the 'exploration' caveat.
- The strongest surviving cut is history_segment = 5) $500 - $750: 10.96% to 20.85% (+9.90%, q = 0).

## Caveats

- The arms were assigned by the original study. I can check that the split looks random, not that it was.
- One exposure, one 30-day window, one retailer. The visit lift may not survive a second mailing to the same list, and this says nothing about long-run customer value.
- No multiplicity correction on the two headline metrics; the segment cuts are corrected because there are a dozen of them.
