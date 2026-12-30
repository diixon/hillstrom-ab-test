# 0006 Continuous integration for the statistics

**Context.** The tests pin numbers a reader can recompute: Wilson intervals, the Newcombe
difference, the bootstrap coverage. They ran only locally, against whatever scipy version
happened to be installed.

**Decision.** `.github/workflows/ci.yml` runs ruff (E9 and F) and `pytest` on every push and
pull request, on Python 3.11 with the packages from `requirements.txt`. The tests build their own
data, so CI never downloads the CSV.

**Alternatives rejected.** Downloading the dataset in CI, which proves the download rather than
the formulas and adds a network dependency to every run. Pinning every package to an exact
version here, which is a separate decision about the environment and is tracked as an issue.

**Consequences.** A formula change now fails in CI. The download, the memo and the chart are
still only exercised by `make analyse` and `make chart` on a machine.
