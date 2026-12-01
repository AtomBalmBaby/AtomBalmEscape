# Benchmarks
 
Original executable benchmarks remain under [tests/](../tests/) to preserve paths and history. See [results](../results/README.md) for the raw records. The v6 benchmark compares JSON and literal delimiters on an OpenAI-compatible chat endpoint.
 
Example (requires a running compatible inference server):
 
```sh
python3 tests/encoding_benchmark_v6.py --cases 1-7 --encodings json-object,jrs-square,jrs-angle --output tests/encoding-results.jsonl
```
 
Use separate run identifiers or append-only logs. Keep JRS identifiers unchanged for reproducibility. The proposed v7 experiment is described in [design history](../docs/DESIGN_HISTORY.md); it is not yet implemented.
