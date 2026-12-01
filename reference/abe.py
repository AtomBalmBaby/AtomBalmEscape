"""Experimental ABE-1 whole-document normalizer (standard library only)."""
import json
import re
import sys

PAIRS = {"square": ("⟦", "⟧"), "angle": ("⟪", "⟫"),
         "corner": ("「", "」"), "guillemet": ("«", "»")}
OPEN = dict(PAIRS.values())
CLOSE = set(OPEN.values())
WS = " \t\r\n"
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")

def scalar_text(value):
    if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ValueError("unpaired surrogate")
    return value

def encode_string(value, profiles=("square", "angle")):
    """Encode a string, falling back to JSON if no permitted pair is safe."""
    scalar_text(value)
    for profile in profiles:
        op, cl = PAIRS[profile]
        if cl not in value:
            return op + value + cl
    return json.dumps(value, ensure_ascii=False)

def normalize(source):
    """Return strict JSON text, preserving number lexemes and string values."""
    scalar_text(source)
    n = len(source)
    i = 0
    out = []
    decoder = json.JSONDecoder()

    def fail(message):
        raise ValueError(f"{message} at character {i}")

    def whitespace():
        nonlocal i
        start = i
        while i < n and source[i] in WS:
            i += 1
        out.append(source[start:i])

    def take(char):
        nonlocal i
        if i >= n or source[i] != char:
            fail(f"expected {char!r}")
        out.append(char)
        i += 1

    def quoted():
        nonlocal i
        if i >= n or source[i] != '"':
            fail("expected quoted JSON string")
        value, end = decoder.raw_decode(source, i)
        scalar_text(value)
        out.append(source[i:end])
        i = end
        return value

    def value():
        nonlocal i
        whitespace()
        if i >= n:
            fail("expected value")
        c = source[i]
        if c == '"':
            quoted()
        elif c in OPEN:
            end = source.find(OPEN[c], i + 1)
            if end < 0:
                fail("missing closing delimiter")
            out.append(json.dumps(source[i+1:end], ensure_ascii=False))
            i = end + 1
        elif c == "{":
            take("{")
            whitespace()
            keys = set()
            if i < n and source[i] == "}":
                take("}")
                return
            while True:
                key = quoted()
                if key in keys:
                    fail("duplicate object member")
                keys.add(key)
                whitespace()
                take(":")
                value()
                whitespace()
                if i < n and source[i] == "}":
                    take("}")
                    return
                take(",")
                whitespace()
        elif c == "[":
            take("[")
            whitespace()
            if i < n and source[i] == "]":
                take("]")
                return
            while True:
                value()
                whitespace()
                if i < n and source[i] == "]":
                    take("]")
                    return
                take(",")
        else:
            for token in ("true", "false", "null"):
                if source.startswith(token, i):
                    out.append(token)
                    i += len(token)
                    return
            match = NUMBER.match(source, i)
            if not match:
                fail("invalid value")
            out.append(match.group())
            i = match.end()

    value()
    whitespace()
    if i != n:
        fail("trailing input")
    return "".join(out)

if __name__ == "__main__":
    try:
        result = normalize(sys.stdin.buffer.read().decode("utf-8"))
        sys.stdout.buffer.write(result.encode("utf-8"))
    except (ValueError, RecursionError) as exc:
        print(f"ABE: {exc}", file=sys.stderr)
        sys.exit(1)
