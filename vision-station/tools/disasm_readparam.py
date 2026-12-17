"""Annotated disassembly of a libgame.so function (read-only on the fork's libgame).
Resolves bl targets to symbols (dynsym + PLT relocations) and adrp/add pairs to C strings."""
import sys, bisect
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
LIB = '/workspace/ffbe-fork/work/apk/lib/arm64-v8a/libgame.so'
f = open(LIB, 'rb'); data = f.read(); e = ELFFile(open(LIB, 'rb'))
segs = [(s['p_vaddr'], s['p_offset'], s['p_filesz']) for s in e.iter_segments() if s['p_type'] == 'PT_LOAD']
def off(va):
    for v, o, n in segs:
        if v <= va < v + n: return o + va - v
def cstr(va, n=80):
    o = off(va)
    if o is None: return None
    end = data.find(b'\0', o, o + n)
    if end <= o: return None
    try:
        s = data[o:end].decode()
        return s if s.isprintable() else None
    except Exception: return None
syms = {}
ds = e.get_section_by_name('.dynsym')
for s in ds.iter_symbols():
    if s['st_value']: syms[s['st_value']] = s.name
# PLT: map plt stub address -> imported symbol via .rela.plt order
plt = e.get_section_by_name('.plt'); rel = e.get_section_by_name('.rela.plt')
if plt and rel:
    base = plt['sh_addr'] + 32
    for i, r in enumerate(rel.iter_relocations()):
        syms.setdefault(base + 16 * i, ds.get_symbol(r['r_info_sym']).name)
addrs = sorted(syms)
def symname(a):
    i = bisect.bisect_right(addrs, a) - 1
    if i >= 0 and a - addrs[i] < 0x4000: return syms[addrs[i]] + ('' if a == addrs[i] else '+%#x' % (a - addrs[i]))
    return hex(a)
def disasm(start, size):
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM); md.detail = False
    regs = {}; out = []
    for ins in md.disasm(data[off(start):off(start) + size], start):
        note = ''
        ops = ins.op_str
        if ins.mnemonic == 'adrp':
            r, imm = ops.split(', '); regs[r] = int(imm.replace('#', ''), 16)
        elif ins.mnemonic == 'add' and '#' in ops:
            p = [x.strip() for x in ops.split(',')]
            if len(p) == 3 and p[1] in regs:
                va = regs[p[1]] + int(p[2].replace('#', ''), 16); regs[p[0]] = va
                s = cstr(va); note = repr(s) if s else hex(va)
        elif ins.mnemonic in ('bl', 'b') and ops.startswith('#'):
            t = int(ops[1:], 16)
            if not (start <= t < start + size): note = symname(t)
        out.append('%x: %s %s %s' % (ins.address, ins.mnemonic, ops, ('; ' + note) if note else ''))
    return out
if __name__ == '__main__':
    name = sys.argv[1]
    for a, n in syms.items():
        pass
    for s in ds.iter_symbols():
        if s.name == name:
            print('\n'.join(disasm(s['st_value'], s['st_size']))); break
