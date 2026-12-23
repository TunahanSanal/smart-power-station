"""Verify firmware response logs using the original, unmodified Python package."""
from pathlib import Path
import sys
if len(sys.argv)!=2: raise SystemExit('Usage: python validation/check_python.py /path/to/Embedded_Systems/src')
sys.path.insert(0,sys.argv[1])
from powerstation.protocol import decode_response,decode_get
from powerstation.models import ERRORS,FAULTS
n=g=0
for f in sorted(Path(__file__).parent.glob('rc1_*results.txt')):
    for line in f.read_bytes().splitlines(keepends=True):
        if not line[:1].isdigit(): continue
        r=decode_response(line);n+=1
        if len(r.payload)==12:
            d=decode_get(r.payload);g+=1
            assert not d.fault_bits&~sum(FAULTS)
        if r.status=='ERR': assert r.payload[0] in ERRORS
print(f'PASS: {n} firmware responses; {g} GET snapshots accepted by original Python decoder; all emitted fault/error codes recognized.')
