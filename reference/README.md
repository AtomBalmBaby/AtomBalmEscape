# Reference implementation
 
The Python prototype implements the experimental ABE-1 draft. It uses the Python standard library only. Run from the repository root:
 
```sh
python3 -m unittest discover -s reference -p 'test_*.py'
python3 reference/abe.py < input.abe > output.json
```
 
Use normalize(text) to produce strict JSON text and encode_string(value) for a literal token with JSON fallback. The decoder accepts all four draft profiles. The C++ implementation and streaming integration remain future work. This is not a security boundary; apply the existing schema and authorization checks after normalization.
