"""Pull the binary interaction parameters Aspen used out of a report written with PROPERTY-REPORT PARAMS."""
import re
def num(v): return float(re.sub(r'(?<=\d)([-+]\d+)$', r'E\1', v))
def read(path, name):
    t = open(path).read().replace('\r', '')
    t = re.sub(r'\n ASPEN PLUS +PLAT:[^\n]*\n[^\n]*\n[^\n]*\n\s*(PARAMETER VALUES \(CONTINUED\) *\n)?', '\n', t)
    out = {}
    for e, body in re.findall(r'TABLE FOR %s +SET = 1 ELEMENT = +(\d+)\n(.*?)(?=TABLE FOR|\Z)' % name, t, re.S):
        v = re.findall(r'(?:MISSING|-?\d+\.\d+(?:[-+]\d+)?)', body)[:4]
        if len(v) == 4 and 'MISSING' not in v[1:3]: out[int(e)] = (num(v[1]), num(v[2]))   # (ij, ji)
    return out
