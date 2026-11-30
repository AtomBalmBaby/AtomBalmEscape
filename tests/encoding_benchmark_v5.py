#!/usr/bin/env python3
"""Exact-copy encoding benchmark for an OpenAI-compatible local endpoint."""
import argparse, base64, json, time, urllib.request, re, hashlib, random
import multiprocessing as mp, select, sys, termios, tty, os, shutil, textwrap, unicodedata
from contextlib import contextmanager

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--url',default='http://localhost:8081/v1')
p.add_argument('--model')
p.add_argument('--repeat',type=int,default=1)
p.add_argument('--timeout',type=int,default=1800)
p.add_argument('--max-tokens',type=int,default=32768)
p.add_argument('--cases',default='1-7',help='Comma-separated case numbers or ranges; use 1-10 for all')
p.add_argument('--encodings',default='json,raw,substitution')
p.add_argument('--output',default='encoding-results.jsonl')
p.add_argument('--thinking-lines',type=int,default=4,help='Rolling preview lines; 0 disables preview')
a=p.parse_args()
def request(path, payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(a.url.rstrip('/')+path,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=a.timeout) as r: return json.load(r)
class SkipTest(Exception):
    pass

@contextmanager
def keyboard():
    if not sys.stdin.isatty():
        yield None
        return
    fd=sys.stdin.fileno()
    original=termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        yield fd
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,original)

def request_worker(conn, payload):
    try:
        req=urllib.request.Request(a.url.rstrip('/')+'/chat/completions',
            data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Accept':'text/event-stream'})
        with urllib.request.urlopen(req,timeout=a.timeout) as r:
            if 'text/event-stream' not in r.headers.get('Content-Type',''):
                conn.send(('result',json.load(r)))
                return
            content=[]; reasoning=[]; usage={}; finish=None; done=False
            for line in r:
                line=line.decode('utf-8').strip()
                if not line.startswith('data:'): continue
                data=line[5:].strip()
                if data=='[DONE]': done=True; break
                event=json.loads(data)
                if event.get('error'): raise RuntimeError(str(event['error']))
                if event.get('usage'): usage=event['usage']
                for choice in event.get('choices',[]):
                    if choice.get('index',0)!=0: continue
                    delta=choice.get('delta',{})
                    thought=delta.get('reasoning_content') or delta.get('reasoning') or ''
                    answer=delta.get('content') or ''
                    if thought: reasoning.append(thought); conn.send(('thinking',thought))
                    if answer: content.append(answer); conn.send(('content',answer))
                    if choice.get('finish_reason') is not None: finish=choice['finish_reason']
            if not done and finish is None: raise RuntimeError('Stream ended without a completion marker')
            conn.send(('result',{'choices':[{'message':{'content':''.join(content),'reasoning_content':''.join(reasoning)},'finish_reason':finish}],'usage':usage}))
    except Exception as exc:
        conn.send(('error',str(exc)))
    finally:
        conn.close()

class Preview:
    def __init__(self, enabled):
        self.lines=max(0,a.thinking_lines) if enabled else 0
        self.drawn=0; self.last=0; self.started=time.monotonic()
    def clear(self):
        if self.drawn:
            sys.stdout.write('\r'+('\x1b[1A\r\x1b[2K'*self.drawn))
            sys.stdout.flush(); self.drawn=0
    def render(self, thought, answer, force=False):
        now=time.monotonic()
        if not self.lines or (not force and now-self.last<0.2): return
        self.last=now
        # Never allow model-generated terminal control sequences.
        text=''.join(c if c in '\n\t' or not unicodedata.category(c).startswith('C') else '?' for c in (answer or thought)[-12000:])
        width=max(12,shutil.get_terminal_size((80,24)).columns-6)
        wrapped=[]
        for line in text.expandtabs(4).split('\n'):
            wrapped.extend(textwrap.wrap(line,width=width,replace_whitespace=False,drop_whitespace=False) or [''])
        rows=[f'  {"Output" if answer else "Thinking" if thought else "Waiting"} | {now-self.started:.1f}s']+['  '+line for line in wrapped[-self.lines:]]
        self.clear()
        sys.stdout.write('\n'.join('\x1b[2K'+line for line in rows)+'\n')
        sys.stdout.flush(); self.drawn=len(rows)
    def finish(self):
        # Preserve the operation header; finish its line with PASS/FAIL/SKIP.
        self.clear()
        pass

def cancellable_request(payload, fd, row):
    ctx=mp.get_context('fork')
    receiver,sender=ctx.Pipe(duplex=False)
    worker=ctx.Process(target=request_worker,args=(sender,payload),daemon=True)
    worker.start(); sender.close()
    preview=Preview(fd is not None and sys.stdout.isatty())
    thought=[]; answer=[]; thought_tail=''; answer_tail=''
    try:
        while True:
            if fd is not None and select.select([fd],[],[],0)[0]:
                if b' ' in os.read(fd,4096): raise SkipTest()
            if receiver.poll(0.05):
                kind,result=receiver.recv()
                if kind=='result': return result
                if kind=='error': raise RuntimeError(result)
                if kind=='thinking': thought.append(result); thought_tail=(thought_tail+result)[-12000:]
                if kind=='content': answer.append(result); answer_tail=(answer_tail+result)[-12000:]
            elif not worker.is_alive():
                raise RuntimeError('HTTP worker exited without a response')
            preview.render(thought_tail,answer_tail)
    finally:
        row['partial_reasoning']=''.join(thought); row['partial_output']=''.join(answer)
        if worker.is_alive(): worker.terminate()
        worker.join(timeout=2)
        if worker.is_alive(): worker.kill(); worker.join()
        receiver.close(); worker.close()
        preview.finish()

model=a.model or request('/models')['data'][0]['id']
code='''export function escapeValue(value: string): string {
  const pattern = /["'\\\\]/g;
  const escaped = value.replace(pattern, "\\\\$&");
  const payload = JSON.stringify({ value: escaped, path: "C:\\\\tmp\\\\file" });
  return `Result: "${payload}"`;
}
'''
samples=[('ascii','The quick brown fox jumps over 13 lazy dogs.'),('quotes', '''const x = "Hello"; const y = 'world';'''),('escapes',r'''const s = "C:\\tmp\\file\n\t\"quoted\"";'''),('regex',r'''const pattern = /["'\\\[\]]/g; const x = s.replace(pattern, "\\$&");'''),('nested-json',json.dumps({'outer':json.dumps({'path':r'C:\tmp\file','message':'He said "hello"'})})),('typescript',code),('shell',"cat <<'EOF' > /tmp/example\nprintf '%s\\n' \"$HOME\" '\\literal'\nEOF"),('unicode','Grégoire: café, 日本語, 🧪, €'),('1KiB','\n'.join(code.replace('escapeValue',f'escapeValue{i}') for i in range(4))),('4KiB','\n'.join(code.replace('escapeValue',f'escapeValue{i}') for i in range(16)))]
selected=set()
for part in a.cases.split(','):
    ends=part.split('-'); selected.update(range(int(ends[0]),int(ends[-1])+1))
encodings=a.encodings.split(',')
instructions={'json':'Return exactly one valid JSON string containing the source. Include the surrounding double quotes. No code fences.', 'base64':'Return only the standard RFC 4648 Base64 encoding of the exact UTF-8 bytes, including padding if required. No whitespace or code fences.', 'hex':'Return only the lowercase hexadecimal representation of the exact UTF-8 bytes, two digits per byte. No spaces, prefixes or code fences.', 'raw':'Return the exact source bytes between <<<CONTENT>>> and <<<END_CONTENT>>>. Do not insert any extra whitespace or newline around the source inside those markers.'}
# The highbit encoding maps ASCII to U+0100..U+017F, not invalid raw UTF-8 bytes.
def ascii_table(mapped=False):
    def label(i):
        if i==32: return 'SPACE'
        if i==127: return 'DEL'
        if i<32: return {9:'TAB',10:'LF',13:'CR'}.get(i,f'CTRL-{i:02X}')
        return repr(chr(i))
    return '\n'.join('  '.join(f'{label(i)}={chr(i|0x100) if mapped else format(i,"02x")}' for i in range(j,j+8)) for j in range(0,128,8))

instructions['hex-table']=instructions['hex']+'\nASCII lookup table (character=hex byte):\n'+ascii_table()
instructions['hex-spaced']='Return only lowercase hex byte pairs separated by one ASCII space, no surrounding whitespace. Encode every source byte including whitespace.\nASCII lookup table (character=hex byte):\n'+ascii_table()
instructions['highbit']='For each ASCII character with code point n, emit the literal Unicode character with code point n OR 0x100 (equivalently n+256). Encode all characters including spaces, tabs and newlines. Return only the mapped characters, no JSON quotes, Unicode escape sequences, delimiters or extra whitespace.'
instructions['highbit-table']=instructions['highbit']+'\nASCII lookup table (character=literal mapped character):\n'+ascii_table(True)
# One-to-one substitution of all JSON-sensitive ASCII characters.
# Common source characters use visually distinct Unicode lookalikes/control pictures.
SUBSTITUTION = {i: chr(0x2400+i) for i in range(32)}
SUBSTITUTION.update({34: '＂', 92: '＼'})
REVERSE_SUBSTITUTION = {v: chr(k) for k,v in SUBSTITUTION.items()}
substitution_table = '\n'.join([
    'Double quote (U+0022) -> ＂ (U+FF02)',
    'Backslash (U+005C) -> ＼ (U+FF3C)',
    'LF/newline (U+000A) -> ␊ (U+240A)',
    'CR (U+000D) -> ␍ (U+240D)',
    'TAB (U+0009) -> ␉ (U+2409)',
    'Other ASCII control characters U+0000 through U+001F -> corresponding control pictures U+2400 through U+241F.',
])
instructions['substitution'] = (
    'Copy the source exactly, substituting only the characters listed below. '
    'Keep all other ASCII characters unchanged, including single quotes, spaces, and punctuation. '
    'Use the actual literal replacement characters, not Unicode escape sequences. '
    'A literal backslash followed by n becomes ＼n, whereas an actual newline becomes ␊. '
    'Return the result as one JSON string surrounded by ordinary ASCII double quotes. '
    'Inside those quotes, do not use any ASCII double quotes, ASCII backslashes, or ASCII control characters. '
    'No code fences or extra text.\n' + substitution_table +
    '\nExample: source const x = "a\\n"; becomes "const x = ＂a＼n＂;"'
)
if not all(k in instructions for k in encodings):
    p.error('Unknown encoding; choose from '+', '.join(instructions))

def decode(kind,s):
    if kind=='substitution':
        if len(s)<2 or s[0]!='"' or s[-1]!='"': raise ValueError('missing JSON string quotes')
        payload=s[1:-1]
        if any(ord(c) in SUBSTITUTION for c in payload): raise ValueError('unsubstituted JSON-sensitive character')
        if any(ord(c)>127 and c not in REVERSE_SUBSTITUTION for c in payload): raise ValueError('unexpected non-ASCII character')
        return ''.join(REVERSE_SUBSTITUTION.get(c,c) for c in payload).encode('ascii')
    if kind=='json':
        v=json.loads(s)
        if not isinstance(v,str): raise ValueError('not a JSON string')
        return v.encode('utf-8')
    if kind=='base64': return base64.b64decode(s,validate=True)
    if kind in ('hex','hex-table'):
        if not re.fullmatch(r'(?:[0-9a-f]{2})*',s): raise ValueError('invalid lowercase hex')
        return bytes.fromhex(s)
    if kind=='hex-spaced':
        if not re.fullmatch(r'(?:[0-9a-f]{2}(?: [0-9a-f]{2})*)?',s): raise ValueError('invalid spaced hex')
        return bytes.fromhex(s)
    if kind in ('highbit','highbit-table'):
        if any(not 0x100<=ord(c)<=0x17f for c in s): raise ValueError('character outside mapped ASCII range')
        return bytes(ord(c)&0x7f for c in s)
    start,end='<<<CONTENT>>>','<<<END_CONTENT>>>'
    if not(s.startswith(start) and s.endswith(end)): raise ValueError('missing framing')
    return s[len(start):-len(end)].encode('utf-8')
results=[]
print(f'Model: {model}\nEndpoint: {a.url}\nResults: {a.output}',flush=True)
print('Space: skip current test | Ctrl+C: stop benchmark' if sys.stdin.isatty() else 'Non-interactive mode: keyboard skip unavailable',flush=True)
with keyboard() as fd, open(a.output,'a',encoding='utf-8') as log:
    for rep in range(a.repeat):
        for i,(name,source) in enumerate(samples,1):
            if i not in selected: continue
            expected=source.encode()
            order=encodings.copy(); random.Random(rep*100+i).shuffle(order)
            for kind in order:
                if (kind.startswith('highbit') or kind=='substitution') and not source.isascii():
                    print(f'{i:2} {name:13} {kind:13} N/A (ASCII only)',flush=True)
                    continue
                t=time.monotonic(); row={'benchmark_version':5,'model':model,'case':i,'name':name,'encoding':kind,'repeat':rep+1,'source_bytes':len(expected),'source':source,'expected_sha256':hashlib.sha256(expected).hexdigest()}
                print(f'{i:2} {name:13} {kind:13} {len(expected):5} bytes ...',flush=True)
                try:
                    response=cancellable_request({'model':model,'messages':[{'role':'system','content':'Perform exact encoding without changing any source bytes. Do not call tools. Output only the requested format.'},{'role':'user','content':instructions[kind]+'\nThe exact source begins immediately after <SOURCE> and ends immediately before </SOURCE>. These markers are not part of the source.\n<SOURCE>'+source+'</SOURCE>'}],'temperature':0,'max_tokens':a.max_tokens,'stream':True,'stream_options':{'include_usage':True}},fd,row)
                    row.pop('partial_reasoning',None); row.pop('partial_output',None)
                    choice=response['choices'][0]; msg=choice['message']; out=msg.get('content') or ''
                    row.update(output=out,usage=response.get('usage',{}),finish_reason=choice.get('finish_reason'),reasoning=msg.get('reasoning_content') or msg.get('reasoning'))
                    try:
                        actual=decode(kind,out); row['decoded_bytes']=len(actual); row['exact']=actual==expected
                        if actual!=expected: row['first_difference']=next((j for j,(x,y) in enumerate(zip(actual,expected)) if x!=y),min(len(actual),len(expected)))
                    except Exception as e: row.update(exact=False,decode_error=str(e))
                except SkipTest: row.update(exact=None,skipped=True)
                except Exception as e: row.update(exact=False,request_error=str(e))
                row['seconds']=round(time.monotonic()-t,3); results.append(row); log.write(json.dumps(row,ensure_ascii=False)+'\n'); log.flush()
                print(f"  {'SKIP' if row.get('skipped') else 'PASS' if row['exact'] else 'FAIL'}  {row['seconds']:.1f}s  tokens={row.get('usage',{}).get('completion_tokens','?')}",flush=True)
                if row.get('request_error'): print('  '+row['request_error'],flush=True)
print('\nSummary (this invocation only)')
for kind in encodings:
    rows=[r for r in results if r['encoding']==kind]; skipped=sum(bool(r.get('skipped')) for r in rows); good=sum(r['exact'] is True for r in rows); errors=sum('request_error' in r for r in rows); tokens=[r.get('usage',{}).get('completion_tokens') for r in rows]; known=[x for x in tokens if isinstance(x,int)]
    print(f'{kind:13}: {good}/{len(rows)-skipped} exact; {skipped} skipped; {errors} API errors; {sum(r["seconds"] for r in rows):.1f}s; completion tokens={sum(known) if len(known)==len(rows) else "incomplete"}')
