# 0004 Benjamini-Hochberg on the segment cuts, not on the two headline metrics

**Context.** Nineteen segment cuts at alpha 0.05 would be expected to produce about one false
positive by chance. Two pre-declared metrics would not.

**Decision.** The two headline metrics are tested without correction. The segment cuts get
Benjamini-Hochberg adjusted q-values, and the memo reports how many survive.

**Alternatives rejected.** Bonferroni over everything (far too conservative for nineteen
correlated cuts). No correction at all (the segment table would be a list of coincidences).

**Consequences.** A cut that is significant raw and not after correction is still in
`segments.csv`, flagged, because hiding it would be worse than showing it with its q-value.
