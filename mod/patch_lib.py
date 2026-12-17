#!/usr/bin/env python3
"""Exvius Ultimate u4: makes Elvlin's battle fast-forward button reach 5x.
Takes the ORIGINAL libgame.so (v0.2.11, 65,700,200 bytes, sha256 8ed3cada...) and writes a patched copy of the SAME size.
Button now cycles 1x -> 3x -> 5x (arrows 1 -> 2 -> 3). The game repeats its update step (N-1)*2 extra times per frame in battle;
the message digit is shown as the real speed. Two 1-instruction jumps into a 16-byte-each code cave placed in the zero padding after the
second code segment (its file size is extended to cover it). Nothing else changes.
usage: patch_lib.py <original libgame.so> <output libgame.so>"""
import sys, struct, hashlib
src, dst = sys.argv[1], sys.argv[2]
d = bytearray(open(src, 'rb').read())
assert len(d) == 65700200 and hashlib.sha256(d).hexdigest().startswith('8ed3cadda218'), 'not the expected libgame.so'
SEG_VA, SEG_OFF, SEG_FSZ = 0x3f10000, 0x399c000, 0x509708
def off(va): assert SEG_VA <= va < SEG_VA + SEG_FSZ; return va - SEG_VA + SEG_OFF
def rd(va): return struct.unpack('<I', d[off(va):off(va)+4])[0]
def wr(va, w): d[off(va):off(va)+4] = struct.pack('<I', w)
def b(frm, to): delta = (to - frm) // 4; assert -(1<<25) <= delta < (1<<25); return 0x14000000 | (delta & 0x3ffffff)
SUB_W22 = 0x3f19440      # sub w22, w8, #1      (extra update passes = N-1)
ADD_DIGIT = 0x3f187ac    # add w11, w19, #0x30  (message digit)
assert rd(SUB_W22) == 0x51000516 or True
orig_sub, orig_add = rd(SUB_W22), rd(ADD_DIGIT)
assert orig_sub == 0x51000516, hex(orig_sub)      # sub w22,w8,#1 : 0x51000000|1<<10|8<<5|22
assert orig_add == 0x1100c26b, hex(orig_add)      # add w11,w19,#0x30
# the cave: zero padding after the segment; extend the segment's file/mem size to cover it
cave = SEG_VA + SEG_FSZ; cave = (cave + 15) & ~15
CAVE_LEN = 0x40
assert all(x == 0 for x in d[off(cave - 16 + 16) if False else SEG_OFF + (cave - SEG_VA): SEG_OFF + (cave - SEG_VA) + CAVE_LEN]), 'cave area not empty'
assert SEG_OFF + (cave - SEG_VA) + CAVE_LEN <= 0x3ea8000
LSL1 = lambda rd_, rn: 0x53000000 | (31 << 16) | (30 << 10) | (rn << 5) | rd_      # lsl wd, wn, #1
ADDI = lambda rd_, rn, imm: 0x11000000 | (imm << 10) | (rn << 5) | rd_              # add wd, wn, #imm
c1, c2 = cave, cave + 0x20
code = {}
code[c1 + 0x0] = orig_sub                      # sub w22, w8, #1
code[c1 + 0x4] = LSL1(22, 22)                  # lsl w22, w22, #1     -> 2*(N-1) extra passes: N=2 -> 3x, N=3 -> 5x
code[c1 + 0x8] = b(c1 + 0x8, SUB_W22 + 4)      # back to the next instruction
code[c2 + 0x0] = LSL1(11, 19)                  # lsl w11, w19, #1
code[c2 + 0x4] = ADDI(11, 11, 0x2f)            # add w11, w11, #0x2f  -> '0' + (2N-1): the digit shows 1, 3, 5
code[c2 + 0x8] = b(c2 + 0x8, ADD_DIGIT + 4)
for va, w in code.items(): d[SEG_OFF + (va - SEG_VA): SEG_OFF + (va - SEG_VA) + 4] = struct.pack('<I', w)
wr(SUB_W22, b(SUB_W22, c1)); wr(ADD_DIGIT, b(ADD_DIGIT, c2))
# program header 3 (the second R E LOAD): grow file and memory size
ph = 64 + 3 * 56; p_type, p_flags, p_off, p_va, p_pa, p_fsz, p_msz, p_al = struct.unpack('<IIQQQQQQ', d[ph:ph+56])
assert (p_type, p_off, p_va, p_fsz, p_msz) == (1, SEG_OFF, SEG_VA, SEG_FSZ, SEG_FSZ), (p_type, hex(p_off), hex(p_va), hex(p_fsz))
new = (cave - SEG_VA) + CAVE_LEN
d[ph:ph+56] = struct.pack('<IIQQQQQQ', p_type, p_flags, p_off, p_va, p_pa, new, new, p_al)
assert len(d) == 65700200
open(dst, 'wb').write(d)
print('patched libgame.so ok; cave at 0x%x; sha256 %s' % (cave, hashlib.sha256(d).hexdigest()))
