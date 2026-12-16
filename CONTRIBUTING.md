# Contributing to Sudanese Language Repository (SLR)

Thank you for helping expand open-source resources for Sudanese Arabic (`ISO 639-3: apd`).

## Data Standards
1. **Authenticity:** Submit genuine Sudanese Arabic vocabulary, expressions, proverbs, or cultural notes. Do not submit machine-generated spam or duplicate entries.
2. **Regional Tagging (`region_label`):** Use one of the approved labels:
   - `sudan_general`
   - `central_sudan`
   - `northern_sudan`
   - `gezira`
   - `eastern_sudan`
   - `kordofan`
   - `darfur`
3. **Module (`module`):** Classify entries under `lexicon`, `corpus`, `cultural_knowledge`, or `translation`.
4. **Public vs. Benchmark Separation:** Experimental or synthetic batches belong exclusively under `data/benchmarks/` and must never be mixed into `data/public/`.
5. **License:** By contributing, you agree to release your contributions under **CC-BY-SA-4.0**.

## Pull Request Workflow
1. Fork the repository and create a feature branch.
2. Ensure all `JSONL` files are valid UTF-8 and pass `unittest` checks.
3. Open a Pull Request targeting `main` for maintainer review.
