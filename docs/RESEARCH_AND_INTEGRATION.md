# ABE: empirical findings, live integration and adaptive instructions

Status: research and implementation proposal, 2026-12-01. This document records the design discussion and evidence through eight v7b passes. It does not amend the normative [ABE-1 draft](../SPECIFICATION.md), promote experimental delimiters into the reference decoder, or claim that Moriarty integration is implemented.

## 1. Objective and motivation

Atom Balm Escape (ABE) is an alternative wire representation for string values in JSON-style documents. The objective is to reduce the total inference effort required for a model to produce an acceptable tool call, especially when arguments contain source code, regular expressions, shell commands, nested JSON, or very long lines. Existing applications consume ordinary decoded strings and should not need to know how they were encoded.

The motivating observation in Moriarty is that models often spend multiple tool-call passes correcting escaping, quoting and related argument mistakes. The engineering objective is a massive reduction in that recovery burden, not the unrealistic promise of eliminating every model error. Reducing ten attempts to two would be a major success; one is ideal. These numbers illustrate the target, not a measured live-agent result.

A missing closing brace or parenthesis is a familiar general model-generation error. ABE is not intended to solve every such mistake. Measure payload encoding separately from outer syntax and operational acceptance; retain strict results so that the actual cost of recovery is not hidden. A correctly encoded payload inside an incomplete object is evidence about the encoding, not a valid executable call.

## 2. Representation and compatibility

An example using the experimental flat-parenthesis profile:

```text
{"path":"src/example.ts","content":⟮const pattern = /\d+/;
const message = "hello";
⟯}
```

The normalizer emits ordinary JSON with correctly escaped string values. JSON parsing then reconstructs the exact original content. Raw strings have no nesting or escape processing; the first corresponding closing delimiter terminates the value. Preserve whitespace, control characters, Unicode scalar values and line endings. Ordinary JSON remains accepted; literal delimiters inside ordinary JSON strings have no special meaning. Do not use raw delimiters for object member names.

A sender must choose a collision-free permitted pair or ordinary JSON when its preferred closing delimiter is present. Never strip, substitute or guess the intended payload. ABE is not itself RFC 8259 JSON, and cannot be enabled blindly on a provider that enforces a standard JSON grammar. Distinguish the provider transport envelope (still ordinary JSON) from the model-generated argument text inside that envelope.

The existing draft and reference implementation support Square, Angle, Corner and Guillemet. v7a/v7b also experiment with other pairs; enabling those in an application requires an explicit experimental allowlist and conformance coverage, not an implicit specification change.

## 3. Benchmark methodology and provenance

The executable scripts are [v7a](../tests/encoding_benchmark_v7a.py) and [v7b](../tests/encoding_benchmark_v7b.py). Raw records: [v7a](../encoding-results-v7a.jsonl), [v7b](../encoding-results-v7b.jsonl). The analysis below is pinned to repository snapshot [267241a](https://github.com/AtomBalmBaby/AtomBalmEscape/tree/267241a8bb3d7218cdc2522bcb7ae9891c94e109) for v7b and [701d127](https://github.com/AtomBalmBaby/AtomBalmEscape/tree/701d127c966a5dd98603c03aa9636975022fb5d5) for v7a.

Both experiments ask the model to reproduce exact source bytes inside an object with a fixed path and a text value. They do not ask it to edit code or invoke a tool. The encoder-specific instruction and example vary; the source and object contract are shared. This isolates a useful subproblem but does not isolate delimiter tokenization from instruction wording.

Model: qwen3.8-flash-next-iq2_xs, local OpenAI-compatible endpoint, temperature 0, maximum 32,768 generated tokens, 180-second per-request wall limit, scheduling seed 0. The scripts randomize encoding order within each fixture and repeat complete suites. Raw response, reasoning, expected hash, exactness, format validity, error and elapsed time are retained; timed-out requests lack final usage counts. Logs are append-only with invocation UUIDs. A timeout consumes real time even if no usage is returned.

### 3.1 v7a delimiter screening

168 valid records, 14 encodings, 12 observations each (quotes, regex, TypeScript, four repetitions across two invocations). No malformed JSONL records. There is no standard JSON control in this particular result file.

| Encoding | Exact / 12 | Mean seconds/attempt | Seconds/success |
|---|---:|---:|---:|
| abe-flat-paren | 12 | 33.6 | 33.6 |
| abe-ceiling | 12 | 41.3 | 41.3 |
| abe-white-tortoise | 12 | 43.9 | 43.9 |
| jrs-square | 12 | 45.7 | 45.7 |
| abe-lenticular | 11 | 26.2 | 28.5 |
| abe-floor | 11 | 38.0 | 41.5 |
| jrs-angle | 11 | 39.6 | 43.2 |
| abe-white-curly | 11 | 49.0 | 53.5 |
| abe-white-paren | 11 | 70.2 | 76.5 |
| abe-binding | 10 | 43.2 | 51.8 |
| abe-single-angle | 10 | 52.3 | 62.7 |
| abe-cjk-square | 10 | 53.9 | 64.7 |
| abe-black-tortoise | 10 | 61.1 | 73.4 |
| abe-image | 9 | 61.6 | 82.1 |

Four perfect-scoring candidates advanced, together with lenticular for speed and floor for low reported token consumption. Flat-paren was fastest of the perfect-scoring candidates. The four finalists' total reasoning/completion tokens were flat-paren 11,997/12,609, ceiling 14,712/15,348, white-tortoise 15,632/16,244, square 16,851/17,463. Three produced exactly 612 non-reasoning tokens; ceiling produced 636. This motivates investigating cognitive overhead rather than payload size alone. Quotes passed 56/56, regex 53/56, TypeScript 43/56; 11 of 16 failures were timeouts.

### 3.2 v7b focused experiment

Seven encodings (six literal profiles plus standard JSON object control), twelve fixtures, ten planned full passes. Six passes completed overnight, then two more in a separate invocation while the machine was otherwise available. Two passes remain optional; productive Moriarty development takes precedence over synthetic testing.

First invocation bdfc5b45-e293-4e6c-8d6c-850964215cf9: 504 records, 396 exact, 419 valid, 72 timeouts, 32,936.26 seconds (9h 9m). Second invocation 51320230-603c-427f-9020-5e0292ad2c10: 168 records, 131 exact, 139 valid, 26 timeouts, 10,906.097 seconds (3h 2m). Both have seed 0 and local pass numbering; the latter repeats schedule positions 1–2 rather than continuing 7–8. Combined 672 unique scheduled records, 527 exact (78.4%), 558 valid (83.0%), 98 timeouts (14.6%), 43,842.357 seconds (12h 10m 42s). There are 96 attempts per encoding. Do not treat these as eight uninterrupted warm passes.

| Encoding | Pair | Exact / 96 | Valid / 96 | Timeouts | Mean s/attempt | s/success |
|---|---|---:|---:|---:|---:|---:|
| abe-ceiling | ⌈ ⌉ | 80 | 83 | 12 | 63.0 | 75.6 |
| abe-flat-paren | ⟮ ⟯ | 80 | 83 | 12 | 63.6 | 76.3 |
| jrs-square | ⟦ ⟧ | 79 | 82 | 14 | 64.6 | 78.5 |
| abe-white-tortoise | ⟬ ⟭ | 78 | 83 | 13 | 64.4 | 79.2 |
| abe-floor | ⌊ ⌋ | 77 | 79 | 13 | 61.8 | 77.1 |
| abe-lenticular | 【 】 | 75 | 79 | 7 | 50.7 | 64.9 |
| json-object | JSON | 58 | 69 | 27 | 88.5 | 146.5 |

Seconds/success = sum of elapsed seconds for all attempts divided by exact successes. This is a throughput/cost proxy, not a measured retry sequence. The two leaders improve strict success rate from 60.4% to 83.3% (22.9 percentage points). Ceiling uses about 48% less measured time per exact success than JSON; lenticular about 56% less. Do not extrapolate these numbers to other models or full agent tasks.

### 3.3 Per-fixture strict exactness (out of eight per cell)

| Fixture | Flat | Ceiling | Square | Floor | Tortoise | Lenticular | JSON |
|---|---:|---:|---:|---:|---:|---:|---:|
| TypeScript | 6 | 6 | 6 | 7 | 8 | 8 | 3 |
| C++ | 7 | 5 | 7 | 6 | 8 | 6 | 7 |
| Python | 8 | 8 | 7 | 8 | 8 | 8 | 7 |
| Shell | 8 | 8 | 8 | 8 | 7 | 6 | 8 |
| Regex | 8 | 8 | 7 | 8 | 8 | 8 | 5 |
| HTML/XML | 8 | 7 | 8 | 7 | 8 | 8 | 8 |
| Nested JSON | 7 | 7 | 7 | 4 | 8 | 2 | 0 |
| Markdown | 8 | 7 | 8 | 8 | 5 | 7 | 7 |
| Long line | 8 | 8 | 8 | 8 | 8 | 8 | 1 |
| Unicode/CR | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Collision fallback | 8 | 8 | 8 | 7 | 8 | 8 | 7 |
| Large mixed | 4 | 8 | 5 | 6 | 2 | 6 | 5 |

Long line (1,494 bytes): all six ABE profiles succeeded in all eight trials, 48/48 versus JSON 1/8 (seven timeouts). ABE average request duration ranged from 55.0 seconds (lenticular) to 71.6 seconds (square), JSON 177.9 seconds. This is directly relevant to long-line editing but is not an actual replace_text test.

Large mixed (3,941 bytes): ceiling 8/8 in 599.2 seconds versus JSON 5/8 in 1,297 seconds. Flat-paren 4/8 and white-tortoise 2/8 show why small-payload screening is insufficient. Ceiling is the strongest initial large-payload candidate; flat-paren is a reliable general challenger and lenticular is a speed candidate.

Nested JSON: standard JSON 0/8; several ABE failures were simply missing the outer closing brace. See classification below.

Collision fixture: 54/56 exact, all 56 syntactically valid, no timeouts. ABE candidates were explicitly instructed to use JSON fallback; this tests prompted fallback, not autonomous collision detection or raw-string throughput. Track effective encoding separately.

### 3.4 Unicode and carriage returns

All 56 Unicode/CR attempts failed strict exactness; 33 timed out and 23 produced valid objects with wrong bytes. The fixture combines accented and combining characters, Japanese, emoji, tab, spaces and CRLF. The first six passes' 17 completed outputs all substituted LF for CR at byte offset 50 while preserving the multilingual text. The later outputs repeat the same pattern, with at least one also changing whitespace. This is a shared failure, not evidence that ABE cannot represent Unicode. The tokenizer, provider, chat template or model may be responsible; no cause has been established.

Diagnostic view excluding this fixture (not a replacement for strict scoring): ceiling and flat-paren 80/88 (90.9%), square 79/88 (89.8%), tortoise 78/88 (88.6%), floor 77/88 (87.5%), lenticular 75/88 (85.2%), JSON 58/88 (65.9%). Isolate CR, LF, CRLF, tabs, trailing spaces, combining marks and non-BMP characters in short separate tests; inspect transmitted prompt and streamed bytes before blaming any layer. Do not normalize line endings to make a benchmark pass.

### 3.5 Distinguishing encoding from structure

Strict operational success requires the entire document to be valid and payload bytes to match. In addition, a retrospective narrow check compared the raw output against the canonical expected ABE object with only its final outer brace removed. Sixteen failures matched exactly:

| Profile | Strict exact | Exact payload + missing outer brace | Diagnostic exact including those cases |
|---|---:|---:|---:|
| Flat-paren | 80 | 1 | 81 |
| Ceiling | 80 | 1 | 81 |
| Square | 79 | 0 | 79 |
| Floor | 77 | 4 | 81 |
| White-tortoise | 78 | 0 | 78 |
| Lenticular | 75 | 10 | 85 |

This narrow classification accounts for all 16 format-invalid completed responses in this snapshot. It does not authorize repairing or executing such calls. The remaining failures comprise 31 syntactically valid but incorrect payloads and 98 timeouts. Diagnostic lenticular payload success is 85/96 (88.5%) including these structural-only cases; its strict acceptance rate remains 75/96. This makes it worth retaining despite lower strict scores.

Future benchmarks should record independent payload exactness, delimiter syntax, outer structure, schema acceptance, authorization, and actual task success. Separate shared reproduction errors (such as CR) from representation-specific escaping errors when supported by evidence; leave ambiguous errors unclassified. Partial timeout output is evidence, not a valid completed response.

### 3.6 Reasoning and warm-run observations

Combined reported completion tokens: 950,345; reasoning tokens: 854,353 (89.9%), non-reasoning: 95,992. Usage exists for 574/672 attempts; missing timeout usage must not be counted as zero when computing token averages. Successful-only averages are also confounded by different payload mixes.

| Pass (chronological) | Exact / 84 | Timeouts | Minutes | Reported completion tokens |
|---|---:|---:|---:|---:|
| 1 | 69 | 9 | 96.5 | 140389 |
| 2 | 64 | 10 | 88.8 | 133019 |
| 3 | 66 | 14 | 92.7 | 115522 |
| 4 | 68 | 10 | 81.8 | 118133 |
| 5 | 65 | 14 | 93.1 | 113938 |
| 6 | 64 | 15 | 95.9 | 110376 |
| 7 (second invocation, local 1) | 64 | 16 | 100.3 | 109937 |
| 8 (second invocation, local 2) | 67 | 10 | 81.5 | 109031 |

No sustained warm-run improvement is established. Declining reported token totals are confounded by missing usage on timeouts, and the interruption makes later passes unsuitable as a continuous warm-run sample. A future --start-pass option should preserve global schedule positions, with run ID, interruption metadata and distinct local/global pass fields. Preserve prior logs.

## 4. Live integration concept (application-independent)

Introduce ABE as an optional extension of the common argument decoder, not as a new type in every tool and not a global replacement for JSON.parse. The preferred architecture is composition: one shared lexical scanner/normalizer feeding the existing parser, then unchanged schema validation, authorization and dispatch.

1. Assemble model-generated argument text from streamed fragments.
2. Identify complete argument framing with a scanner that understands ordinary quoted JSON strings and enabled ABE raw strings.
3. Normalize raw literal values into standard JSON string tokens using a correct serializer; preserve exact content.
4. Parse the complete normalized document; enforce the chosen strictness and existing validation policies.
5. Dispatch normal typed arguments through existing authorization and handlers.
6. Store original and normalized representations where existing evidence policy permits, and record parsing outcomes.

Ordinary JSON must continue to work with ABE enabled or disabled. Support multiple permitted pairs in one document, multiple raw fields, nested objects/arrays, empty strings, delimiter characters in quoted strings, escaped ordinary JSON strings, code fences, braces and apparent tool tags inside raw payloads. Detect incomplete raw strings and outer objects. Do not rescan decoded string values as syntax. The parser should not silently fix collisions or infer missing bytes. Existing lenient JSON repair is a separate policy; preserve baseline behavior for ordinary JSON and distinguish any repair from successful ABE normalization. Reject malformed ABE rather than letting permissive fallback reinterpret it as a different tool call.

The ABE description is format guidance, not the decoder contract. The provider/model can prefer one allowed profile while the decoder accepts configured alternatives and ordinary JSON. Start opt-in with a small explicit allowlist; no unsupported profile guessing.

## 5. First live implementation subject: Moriarty

Moriarty is a VS Code/VSCodium coding-agent extension and the first proposed application integration. Its real workload, including source reads, long-line replacement, multi-range edits and file creation, provides a practical test of whether ABE reduces agent retries while productive work continues.

### 5.1 Verified existing implementation points

Inspected public mirror snapshot [721aaef](https://github.com/AtomBalmBaby/Moriarty/tree/721aaefea4e80d7419710d1e470bcfb5d35f19a4), especially [src/extension/tools/protocol.ts](https://github.com/AtomBalmBaby/Moriarty/blob/721aaefea4e80d7419710d1e470bcfb5d35f19a4/src/extension/tools/protocol.ts). The current local worktree may be newer; recheck actual target branch before editing.

| Symbol | Current responsibility | Proposed integration |
|---|---|---|
| findToolCall | Locate text-mode calls and determine complete object extent | Pass enabled profile policy; do not interpret raw payload markers as boundaries |
| objectEnd | Count JSON braces while respecting ordinary quoted strings | Share ABE-aware lexical scanner; distinguish incomplete from malformed |
| trailingJsonCall | Find unframed JSON calls at reply end | Ensure candidates inside raw payloads cannot become calls |
| parseJsonCall | Parse envelope, argument aliases and fallback syntax | Normalize ABE before parsing; reject malformed ABE explicitly |
| parseLenientJson | Strict JSON.parse, then repairJson retry | Integrate normalization at the shared boundary; separate repair telemetry |
| repairJson | Escape raw controls and invalid escapes; repair bare keys/trailing commas | Never run repair over unnormalized raw content; define interaction tests |
| asArgs | Convert nested string argument documents to objects | Route argument documents through configured decoder, not individual payload strings; propagate errors |
| parseCallSyntax / splitArguments / literalValue | Legacy function-style syntax | Audit, explicitly support or reject ABE here; no accidental fallback |
| toolDefinition | Native provider tool name, description and JSON schema | Render effective format guidance only on compatible paths |
| toolInstructions | Text-mode tool signature and example / native guidance | Render shared encoding guidance once, with an accurate format example |

Important: objectEnd presently only tracks ordinary quoted strings and braces. ABE payloads can contain arbitrary braces, quotes, fences and tags. Changing JSON.parse alone would therefore be insufficient. The scanner must understand string boundaries before selecting an object extent. The code also has permissive legacy fallback and empty-argument fallback behavior; audit error propagation so malformed arguments cannot become an apparently valid empty object. Do not expand legacy repair behavior as part of the first experiment.

Native OpenAI-compatible tool calling has not yet been fully traced. Audit native response adapters, streaming argument assembly, gateway/P2P paths, MCP argument coercion and tool dispatch. Some providers may parse or constrain arguments before Moriarty receives them; if a JSON grammar blocks ABE, use a compatible text-mode path or leave ABE disabled. Do not claim native support until verified. Do not change transport JSON, tool-result JSON, database/config parsing or unrelated web/gateway JSON parsing.

### 5.2 Proposed initial patch

- New src/extension/tools/abe.ts (illustrative path): pure shared scanner and normalizer, configurable profile registry, typed parse diagnostics. Prefer linear scanning, existing resource limits and no third-party parser dependency unless justified. Share framing logic with protocol.ts.
- Extend protocol.ts and whichever native adapter paths actually consume raw argument documents. Keep strict ordinary JSON compatibility and explicitly scope ABE to enabled model-output arguments.
- Add provider/model configuration: enabled (default false), preferred profile, accepted experimental profiles, effective format description and reset to built-in defaults. Provider capability gate distinguishes text and native modes. Proposed first profile ceiling or flat-paren; retain lenticular and square as comparators.
- Insert effective format guidance into the existing tool-format definition/prompt construction, not every tool handler. ToolSpec already has description, parameter descriptions, guidance and optional schema. A provider-facing custom encoding field is not assumed to exist. Keep the authoritative schema unchanged; render guidance once per applicable request where possible.
- Preserve existing tool handlers, evidence semantics, approvals, path restrictions, fingerprints, multi-range ordering and atomicity. Tools receive ordinary decoded strings. No per-tool codec duplication.
- Log original representation, effective pair(s), standard JSON versus ABE, parsing outcome and existing repair use. Use the existing project database/evidence policy rather than an unrelated logging subsystem; avoid needless duplicate payload retention.

Example (illustrative argument names, verify actual replace_text schema before use):

```text
{"name":"replace_text","arguments":{"path":"src/example.ts","old_text":⟮const x = "hello";⟯,"new_text":⟮const x = "world";⟯}}
```

Normalizes to standard JSON with old_text and new_text as ordinary escaped strings. The existing tool executes only after its normal validation and approval checks.

### 5.3 Verification gates

Offline: round-trip tests for every enabled pair, mixed standard/ABE values, nested objects and arrays, multiple raw values, ordinary strings containing delimiter characters, empty values, exact CR/LF/tab and Unicode, backslashes, quotes, braces, code fences and tag markers. Reject missing closers, unexpected delimiters, malformed object structure, illegal key positions, ambiguous collisions, invalid Unicode and duplicate keys under the ABE contract. Test every possible streaming split across representative calls (including delimiter and surrogate boundaries), incomplete calls, multiple calls, nested fake calls and trailing prose. Verify ordinary JSON and legacy protocol regression suites with ABE disabled and enabled. Ensure no premature dispatch and no authorization bypass. Test native path with a compatible mock provider before live use.

Live: run ordinary real development tasks with ABE on/off, beginning with low-risk test workspace edits. Use the same model/provider, task fixtures, permissions and tool schema where practical; record model revision, sampling, context, schema and instruction fingerprints. Track time to first accepted call, attempts per logical operation, malformed arguments, encoding versus structure failures, rereads, recovery tokens, total wall time, task success and independent file verification. Compare matched tasks or randomized paired trials; uncontrolled real-work telemetry is useful but not causal evidence. Record provider rejection separately from model encoding failure. Missing usage remains unknown. Do not count an accepted parse as proof the model intended the right edit.

Particular tests: create_file large content; edit_lines multi-range payloads and fingerprints; replace_text on a long single line including multiple matching substrings and quotes; embedded JSON and regex; shell arguments without changing existing command restrictions. Use deterministic expected file hashes/diffs, no-op/rollback checks and unchanged unrelated files.

Rollout: small opt-in experimental patch before the broader tool-system rework if feasible; disable instantly by provider/model setting. Keep baseline and previous descriptions available. No production default until evidence supports it. This document proposes work; it does not claim any code changes in Moriarty.

## 6. v8: model-generated encoding descriptions

The current instructions are human/AI-authored prose and examples. The model spends much more time reasoning than emitting text. Instead of guessing the ideal explanation, ask the model to discover it.

Discovery phase: generate many deterministic before/after pairs (initially 20–30; vary count later) for each profile and the JSON control. Include empty strings, quotes, backslashes, whitespace, source code, nested JSON and relevant collision examples. Use unambiguous framing and identical source pairs across encodings. Ask: "Examine all before-and-after examples. Identify the transformation and explain its rules in no more than two sentences." Do not disclose the rule or the ABE name. Retain the response verbatim with model/provider, generation parameters, examples, profile and usage.

Application phase: use that exact model-generated description as the encoding instruction in fresh requests, without original discovery examples or conversation and without human correction. Supply unseen payloads with a shared neutral task wrapper and output contract. Do not accidentally add explicit encoding hints in the wrapper. The decoder and expected payload are chosen by the experiment, never by the generated description.

Compare existing v7b instructions, self-generated instructions, descriptions generated by a different model and examples-only prompts. Include short and long payloads, multiple independent description generations and held-out final evaluation. Record discovery overhead separately and amortize it across subsequent calls. Measure strict acceptance, payload exactness, structural errors, tokens, elapsed time, timeout rate and actual retry cost. Preserve every candidate including poor descriptions; no cherry-picking. A shorter description is not automatically better. Calibrate against the baseline and validate on held-out fixtures.

This is adaptive instruction calibration, not model weight training. A successful result could allow Moriarty to calibrate an encoding description per model, reuse it for all applicable tools, and reduce repeated prompt and reasoning overhead. It could also be ineffective; retain the default when the benefit is not demonstrated.

## 7. Broader tool-system rework: discoverable, writable environmental knowledge

The owner proposes investigating the broader idea during Moriarty's planned tool-system rework, where tool inventory, selection and documentation are already in scope. Instead of dumping every manual into every prompt, expose a discoverable tool tree with categories, search and authoritative schema access. The model can explore its permitted environment, try representative operations in a test workspace, learn relationships between tools and maintain its own concise operating guidance.

Proposed tool_describe read/write (and reset) interface: retrieve the effective description, its source/scope and optionally authoritative schema separately; persist model-generated descriptions at a selected scope; reset to inheritance. Tool identifiers and schemas are authoritative; text descriptions and examples are adaptable. The model can learn the best way to describe a tool or workflow, but cannot change required arguments, authorization, permissions or implementation merely by editing its manual.

Default descriptions come from the existing tool registry. Proposed precedence, subject to experiments: provider+model override, model override, provider override, default. Use stable identifiers and schema fingerprints to detect stale descriptions. Store authoritative runtime descriptions in the unified project database, not in transient chat context. The model's description persists across restarts, context compaction and future conversations.

For portability, use a simple .twinny/tool-descriptions.json import/export file. No elaborate UI is needed initially. Export from the database; import with validation and explicit merge/replace semantics. Avoid competing runtime sources of truth or silently overriding local profiles. An illustrative exchange structure:

```json
{
  "version": 1,
  "defaults": {"tools": {}, "encodingDescriptions": {}},
  "providers": {
    "strata": {
      "tools": {},
      "models": {
        "example-model": {
          "tools": {"edit_lines": {"description": "Model-generated guidance"}},
          "encodingDescriptions": {"abe-ceiling": "Model-generated format guidance"}
        }
      }
    }
  },
  "models": {}
}
```

This is a proposed format, not a finalized schema. Include profile identity, provider/model scope, schema fingerprint, source and revision as needed. Encoding descriptions should live in the common format guidance rather than be duplicated per tool.

For ABE calibration alone, keep the mechanism lightweight: examples, two-sentence description, test, compare, save. For general tool instruction calibration, stronger safeguards become important: distinguish authoritative constraints from editable prose, separate training and held-out tests, validate improvements against baseline, configurable budgets, revision history and rollback, explicit scope and no permission escalation. Treat imported and learned text as untrusted candidate guidance until validated. A model discovering a better way to use read_file and edit_lines together should be able to retain that knowledge without changing the fingerprint or rollback requirements.

This idea may eventually generalize to application familiarization in Alice, where tools and applications can be discovered and relationships learned through experiment. That is a longer-term research direction, not a prerequisite for ABE or Moriarty's first patch.

## 8. Next steps and unresolved decisions

- Continue v7b only when inference capacity is available; preserve both invocation IDs and note the interrupted schedule. Do not delay Workstream B merely to complete synthetic passes.
- Isolate CR normalization (proposed v7c); distinguish tokenizer, prompt serialization, model and streaming transport.
- Implement v8 pattern discovery and instruction replay; compare held-out results with fixed baseline.
- Implement opt-in Moriarty shared parser/framing experiment and live telemetry; trace native adapters and provider grammar first.
- Evaluate realistic edits (proposed v9), especially long-line replace_text, using deterministic outcomes and measured retries.
- Evaluate other model families, quantizations and providers. Current data represent one model and repeated fixed fixtures; they are not independent draws from all coding tasks.
- Decide which experimental delimiter pairs, if any, to add to the normative specification and reference decoder after conformance and empirical review.
- Investigate discoverable tool tree and read/write descriptions during the broader tool-system rework, alongside tool selection/authorization separation.

The evidence supports a live opt-in experiment, not a universal performance claim. ABE's value is ultimately fewer failed tool calls, fewer recovery cycles and less inference expenditure for correct work. The next phase should measure that outcome directly.
