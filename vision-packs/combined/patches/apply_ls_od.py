#!/usr/bin/env python3
"""Vision loader change for Leader Skills + Overdrives (Vision Forge, sinzero311). Edits a COPY of VisionLoader.java in place:
  1. CLIENT_TOKENS gains F_LEADER_SKILL_MST (hJRV5oB0) and F_OVER_DRIVE_MST (4vVe2hpL): plain JSON rows in data r53 (libgame.so table list).
  2. OUR_ART also accepts the game's own Overdrive art names (unit_anime_<id>_OD.png, unit_cgg_<id>_OD.csv, unit_overdrive_cgs_<id>_OD.csv).
  3. LOADER_VERSION becomes 17 (packs with Leader Skills/Overdrives say min_loader 17).
    python3 apply_ls_od.py VisionLoader.java"""
import re, sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
if '"F_OVER_DRIVE_MST", "4vVe2hpL"' not in s:
    a = '{"F_SWITCH_MST", "T46RpNZH"}};'
    assert a in s, 'token table end not found'
    s = s.replace(a, '{"F_SWITCH_MST", "T46RpNZH"},\n            // Leader Skills and Overdrives (Vision loader 17): plain JSON rows in data r53 (content-003 Ver61_hJRV5oB0.dat, season5-data-r40 Ver4_4vVe2hpL.dat).\n            // Leader skill ids 7718xxxxx; Overdrive rows are keyed by the unit series 777xxxxxx (2 rows each: EX 0 = NV form, EX 1 = NV+ form).\n            {"F_LEADER_SKILL_MST", "hJRV5oB0"}, {"F_OVER_DRIVE_MST", "4vVe2hpL"}};', 1)
a = 'Pattern.compile("_77\\\\d{7}\\\\.(?:png|csv)$");'
if a in s:
    s = s.replace(a, 'Pattern.compile("_77\\\\d{7}(?:_OD)?\\\\.(?:png|csv)$");   // Overdrive art keeps the game' + "'" + 's own _OD suffix', 1)
assert '(?:_OD)?' in s, 'OUR_ART not updated'
m = re.search(r'public static final int LOADER_VERSION = (\d+);', s)
if int(m.group(1)) < 17:
    s = s[:m.start()] + 'public static final int LOADER_VERSION = 17;   // Leader Skills + Overdrives (F_LEADER_SKILL_MST, F_OVER_DRIVE_MST, _OD art)' + s[m.end():]
open(p, 'w', encoding='utf-8').write(s); print('ls-od loader change applied: LOADER_VERSION', re.search(r'LOADER_VERSION = (\d+)', s).group(1))
