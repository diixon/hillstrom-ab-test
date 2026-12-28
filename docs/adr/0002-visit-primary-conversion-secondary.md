# 0002 Visit rate primary, conversion rate secondary

**Context.** Conversion at about 1% needs far more traffic to resolve than a visit rate at
about 11%. Choosing the metric after seeing the p-values is the oldest way to fool yourself.

**Decision.** Visit rate is the primary metric because it is the outcome the e-mail is designed
to move. Conversion is pre-declared secondary and reported as measured.

**Alternatives rejected.** Making conversion primary (underpowered at this sample size: the
memo reports 94% power for a 10% lift on visits, and a 10% lift on a 1% conversion rate would
need several times the traffic). Reporting both without declaring one (turns two tests into a
fishing trip).

**Consequences.** The memo's recommendation rests on visits, with conversion as support. Both
are in `results.json` with their intervals, so a reader can disagree with the choice.
