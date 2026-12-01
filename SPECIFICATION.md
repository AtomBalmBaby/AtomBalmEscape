# Atom Balm Escape (ABE-1)
 
Status: experimental draft; not an Internet standard.
 
## 1. Scope
 
ABE extends RFC 8259 JSON with an optional literal representation of individual string values. Ordinary JSON remains valid. ABE is a wire representation, not a new data model. Normalize to JSON before schema validation or tool execution.
 
## 2. Syntax
 
In a JSON value position, a string may be written using one of the following pairs (actual Unicode scalar values, not escape sequences):
 
| Profile | Opening | Closing | Historical v6 identifier |
|---|---|---|---|
| ABE-Square | U+27E6 ⟦ | U+27E7 ⟧ | jrs-square |
| ABE-Angle | U+27EA ⟪ | U+27EB ⟫ | jrs-angle |
| ABE-Corner | U+300C 「 | U+300D 」 | jrs-corner |
| ABE-Guillemet | U+00AB « | U+00BB » | jrs-guillemet |
 
Square is the initial reference candidate; Angle is an alternative under evaluation. The other two are experimental. The draft reference decoder accepts all four profiles in a single document. ABE strings may appear as object values, array elements or the root value, never as object member names. Ordinary quoted JSON strings retain RFC 8259 escaping rules. An opening delimiter within an ordinary JSON string has no special meaning.
 
The first corresponding closing delimiter terminates an ABE string. There is no nesting or escape syntax inside it. Every intervening scalar, including an opening delimiter, other delimiter types, backslashes, quotation marks, spaces, tabs, CR and LF, is literal. Do not strip whitespace or normalize Unicode or line endings. Empty strings are permitted.
 
Example:
 
```text
{"path":"src/a.ts","content":⟦const s = "hello";
const re = /\d+/;
⟧}
```
 
Normalizes to:
 
```json
{"path":"src/a.ts","content":"const s = \"hello\";\nconst re = /\\d+/;\n"}
```
 
## 3. Collision handling
 
A sender MUST NOT use a pair whose closing delimiter occurs in the intended payload. Select a permitted collision-free pair or fall back to an ordinary JSON string. Never silently remove, escape or split a collision. A receiver cannot reconstruct an intended payload from an ambiguous or prematurely terminated literal. It MUST reject malformed syntax, not guess at a repair.
 
## 4. Processing
 
Input is UTF-8 without a BOM; reject malformed UTF-8 and unpaired surrogate code points. Scan ordinary JSON string tokens with normal escape awareness; recognize literal tokens only in value positions. Replace each literal token with the equivalent JSON-escaped string. Parse the entire normalized document, rejecting trailing text, invalid JSON, duplicate object names, non-finite numeric constants and unpaired surrogates. Preserve ordinary JSON numeric lexemes during normalization; no numeric conversion or key sorting is required. Here “normalized JSON” means standard JSON with equivalent values, not RFC 8785 canonical JSON.
 
Applications MUST explicitly opt into ABE and agree on supported profiles. For tool calls, assemble the complete argument document (including streamed fragments) before accepting it, normalize, parse, validate the existing tool schema and enforce existing authorization. No tool may execute on a partial or malformed document. Resource limits remain the receiver's responsibility. The prototype is a whole-document decoder, not a streaming execution engine.
 
## 5. Compatibility
 
ABE is not valid JSON until normalized. Existing JSON libraries, transport envelopes and constrained generation grammars do not automatically support it. Ordinary JSON is the interoperability fallback. This draft specifies no provider negotiation wire protocol. Historical benchmarks used selected profiles in isolation; mixed-profile and full tool-call tests are a separate next step.
