# 0003 Wilson intervals, and Newcombe for the difference

**Context.** Conversion rates are near 1%. The textbook normal approximation to the binomial
produces intervals that can cross 0 and understates the width near the boundary.

**Decision.** Each proportion gets a Wilson score interval; the difference gets Newcombe's
hybrid score interval (method 10), built from the two Wilson intervals.

**Alternatives rejected.** The normal approximation (wrong shape at these rates). A bootstrap
(needs a seed and a loop to explain, and gives nearly the same answer at n = 21,000). Fisher's
exact test (correct, and it answers a slightly different question than the z-test the memo
quotes, so mixing the two would confuse the reader).

**Consequences.** The test statistic is still the pooled z; the interval comes from a different
method, which is standard practice and is stated in the memo.
