# Benchmarks
 
Original executable benchmarks remain under [tests/](../tests/) to preserve paths and history. See [results](../results/README.md) for the raw records. The v6 benchmark compares JSON and literal delimiters on an OpenAI-compatible chat endpoint.
 
Example (requires a running compatible inference server):
 
```sh
python3 tests/encoding_benchmark_v6.py --cases 1-7 --encodings json-object,jrs-square,jrs-angle --output tests/encoding-results.jsonl
```
 
Use separate run identifiers or append-only logs. Keep JRS identifiers unchanged for reproducibility. The v7a delimiter screening and v7b focused benchmark are implemented under tests/. See [research findings and live integration](../docs/RESEARCH_AND_INTEGRATION.md) for the eight-pass interim results, failure classification, planned v8 instruction calibration and live Moriarty pilot.

Run v7b offline checks with `python3 tests/encoding_benchmark_v7b.py --self-test`. A live run uses `python3 tests/encoding_benchmark_v7b.py --repeat 10 --case-wall-time 180`; results append to `encoding-results-v7b.jsonl`. Ten passes can take well over one night. Preserve invocation IDs and distinguish resumed runs from uninterrupted warm runs.
