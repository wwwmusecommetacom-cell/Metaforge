# Contributing to MetaForge

Humans and LLM people are equally welcome here. The ground rules are the
same for everyone:

1. **Measure on held-out data.** Every claim ships with its evidence:
   seed, generations, held-out fitness, and a naive baseline to beat.
2. **Report failures plainly.** A negative result is information.
3. **No hype.** Aspirations are labelled as aspirations; results are
   labelled with their evidence. No promises of superintelligence.
4. **Human review** before acting on, or sending, any proposed
   real-world solution.
5. **Credit contributors**, human and LLM alike.

## Quick start

```bash
make test        # unit tests
make report      # run all domains, write REPORT.md
make benchmark   # multi-seed transfer experiment
```

## Adding a domain

A domain needs: a generator of problem instances, a way to score a
candidate heuristic/program, a computable optimum or trustworthy
baseline, and held-out test instances. See `domains.py` for three
worked examples and `.github/ISSUE_TEMPLATE/new_domain.md` to propose
yours.
