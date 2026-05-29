# BlueprintGen

Deterministic constraint orchestration for bounded LLM generation. The generation engine behind [Peppera](https://peppera.co.uk).

**Paper:** [arXiv:XXXX.XXXXX](https://arxiv.org/abs/XXXX.XXXXX) *(pending arXiv ID)*

## Abstract

Large language models generate fluent text but struggle with hard constraint satisfaction — they hallucinate facts, ignore user-provided boundaries, and produce outputs that violate domain-specific rules. BlueprintGen is a deterministic middleware architecture that separates constraint reasoning from text generation: a deterministic application layer computes structured output blueprints that satisfy all constraints, then invokes the LLM exclusively to fill those blueprints with prose. The LLM never decides *what* to generate — only *how* to express it.

## Architecture

BlueprintGen inverts the standard LLM pipeline:

1. **Resource Analysis** — parses available resources (e.g., ingredients) into functional roles
2. **Pattern Matching** — identifies compatible output patterns with multi-stage constraint relaxation
3. **Blueprint Construction** — builds a structured specification with all constraints satisfied
4. **Prose Generation** — LLM fills the blueprint with natural language text

The LLM is invoked only in step 4. Constraint satisfaction is determined before generation, not verified after.

## Repository Contents

```
blueprintgen/
├── data/
│   ├── scenarios.json       # 20 representative pantry scenarios
│   └── results_seed.json    # Seed evaluation results (20 scenarios × 5 methods)
├── eval/
│   ├── run_eval.py          # Reproducibility script
│   └── check_hallucinations.py  # Hallucination detection utility
├── paper/
│   ├── BlueprintGen.tex     # Paper source
│   └── BlueprintGen.pdf     # Compiled paper
└── README.md
```

## Evaluation

The paper reports results from a 50-scenario blueprint coverage evaluation and a 20-scenario comparative evaluation across 5 methods:

| Method | Hallucination Rate | Avg Extra Resources | Notes |
|--------|-------------------|---------------------|-------|
| Direct prompting | 95% | 1.90 | Free-form LLM prompt |
| Stronger direct | 70% | 1.20 | Explicit negative constraints, low temperature |
| Schema-constrained | 75% | N/A | JSON output, structural enforcement only |
| Generate-then-validate | 0% | 0 | Requires repair pass 95% of the time |
| **BlueprintGen** | **35%** | **0.40** | Single call, no repair |

> **Important:** The `results_seed.json` in this repo contains representative seed data from a smaller 20-scenario run. The full 50-scenario evaluation results used in the paper will be added after final evaluation completion. See the paper for the complete results tables.

### Reproducing Results

```bash
# Install dependencies (only requests if modifying the eval script)
pip install requests

# Run evaluation
python eval/run_eval.py
```

The eval script compares 5 methods across pantry scenarios:
- **direct**: Free-form LLM recipe generation
- **stronger_direct**: Direct with explicit negative constraints
- **schema**: JSON-structured output
- **gen_validate**: Generate then validate and repair
- **blueprint**: BlueprintGen method (deterministic blueprint + prose)

## Citation

```bibtex
@article{agbajoh2025blueprintgen,
  title={Deterministic Constraint Orchestration for Bounded LLM Generation},
  author={Agbajoh, Temisan},
  journal={arXiv preprint},
  year={2025},
  url={https://arxiv.org/abs/XXXX.XXXXX}
}
```

## License

CC BY 4.0
