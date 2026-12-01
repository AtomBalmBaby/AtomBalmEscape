# Atom Balm Escape (ABE)

**Escape the escaping.**

Atom Balm Escape is an experimental serialization technique that uses alternative string delimiters within JSON-style structures to reduce escaping complexity, inference overhead and content-reproduction errors in large language model outputs.

Instead of asking a model to repeatedly escape source code, regular expressions or embedded JSON, ABE lets individual values be expressed literally. The surrounding object remains ordinary JSON syntax.

```text
{"path":"src/example.ts","content":⟦const pattern = /\d+/;
const message = "hello";
⟧}
```

After normalization, the result is standard JSON and can be consumed by existing parsers. No special string type is required by the application.

## Status

ABE-1 is an experimental draft, not a standard or production-ready transport. Square delimiters (⟦ ⟧) are the initial candidate; Angle (⟪ ⟫) is another candidate. The experimental decoder also supports Corner and Guillemet profiles. A payload containing a selected closing delimiter must use another permitted profile or ordinary JSON. ABE is independent of any particular model, inference server or coding agent.

## Repository

- [Specification](SPECIFICATION.md): syntax, collision rules and validation.
- [Reference implementation](reference/README.md): Python prototype and conformance tests.
- [Design history](docs/DESIGN_HISTORY.md): motivation, earlier experiments and next steps.
- [Research findings and live integration](docs/RESEARCH_AND_INTEGRATION.md): v7a/v7b analysis, Moriarty pilot and adaptive instruction calibration.
- [Benchmarks](benchmarks/README.md): existing scripts and future experiments.
- [Results](results/README.md): original machine-readable evidence.
- [Authors](AUTHORS.md): project origin and contributions.

Historical scripts and results retain their original JRS identifiers and paths under tests/. Exact reproduction, syntax validity, elapsed time and token counts are separate metrics. Early experiments motivate further evaluation rather than establish a universal performance advantage.

## Quick start

```sh
python3 -m unittest discover -s reference -p 'test_*.py'
python3 reference/abe.py < input.abe > output.json
```

Normalize complete documents before schema validation and authorization. Never execute incomplete or malformed tool arguments.

## Collaboration

The authoritative repository is [GitLab](https://git.vandebelt.org/AtomBalmBaby/atombalmescape); GitHub is its public mirror and a collaboration point. Changes proposed on GitHub should be incorporated into GitLab before mirroring the authoritative main branch.

License selection is pending the project owner's decision. No license grant is implied by this draft.
