# Design history
 
ABE arose while investigating exact-copy failures and inference overhead in LLM coding-agent tool arguments, particularly source containing nested JSON, regexes, quotes, backslashes and long lines. The goal is to eliminate unnecessary escaping for selected values without replacing the surrounding JSON structure.
 
Early experiments compared ordinary JSON with raw copying, hexadecimal and other character mappings. These are separate encoding experiments, not ABE profiles. Character substitution did not solve the general exact-copy problem. The v6 experiment instead changed only the string delimiters, preserving the payload itself. The historical name JRS and identifiers jrs-square, jrs-angle, jrs-corner and jrs-guillemet remain unchanged in original scripts and records.
 
The project name is Atom Balm Escape (ABE), with the motto **Escape the escaping.** The independent project is not tied to Moriarty, ALICE, Strata or a particular model.
 
The initial profile recommendation is Square, with Angle as a challenger; this is provisional. Collision handling uses an alternate supported pair or ordinary JSON. No new escape system is introduced inside literal values.
 
## Next experiment
 
Benchmark v7 should exercise complete tool argument objects, multiple ABE strings, ordinary strings beside literal values, nested objects and arrays, long-line edits, closing-delimiter collisions and exact UTF-8 output. Preserve per-run records append-only; include model/provider, settings, case/encoding, elapsed time, token counts, syntax validity, exact bytes and errors. Separate chat-output tests from native-tool transport and actual file-write tests. Do not infer general performance from a single model or small sample.
