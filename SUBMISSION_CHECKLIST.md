# Submission checklist

- [x] Original problem statement suitable for large industrial organisations.
- [x] At least two distinct agents; seven roles are implemented.
- [x] Clear division of responsibility.
- [x] Supervisor plus Parallel-and-Aggregator orchestration.
- [x] LangGraph implementation.
- [x] MCP server with read-only industrial evidence tools.
- [x] RAG-style SOP retrieval.
- [x] Failure retry and structured fallback.
- [x] Human approval gate.
- [x] Working CLI and dashboard.
- [x] Synthetic dataset and reproducible generator.
- [x] Tests and evaluation scenarios.
- [x] Detailed README and design documentation.
- [x] No private company data.
- [ ] Create the GitHub repository under the submitter's account.
- [ ] Add final dashboard screenshot to `docs/assets` after local review.
- [ ] Confirm repository visibility and clone it once in a clean directory.
- [ ] Submit the GitHub URL through the official Google Form by 7 July 2026.

## GitHub publishing commands

Run these commands inside the clean submission folder after creating an empty GitHub repository:

```bash
git init -b main
git add .
git commit -m "Build PlantOps Guardian multi-agent industrial copilot"
git remote add origin https://github.com/YOUR_USERNAME/plantops-guardian.git
git push -u origin main
```

Then clone the public repository once, follow the README setup, run `make quality`, and submit the verified repository URL.
