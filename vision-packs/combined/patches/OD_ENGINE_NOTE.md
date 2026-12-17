# Overdrive tables on the phone: what Re:BORN's loader must do

Vision Forge, sinzero311, Dec 16 2026. For the "Vision pack partly applied: 1 step(s) skipped" report on loader 17.

## What the real data shows
- Global Overdrive table: `F_OVER_DRIVE_MST`, client file `Ver4_4vVe2hpL.dat` (token `4vVe2hpL`, key `xr2v7aZV`; registry `keyF_OVER_DRIVE_MST` = 4).
  The copy on the box is `research/ldod/season5-data-r40/native/mst/Ver4_4vVe2hpL.dat`: plain JSON rows, 158 rows.
  Its decoded mirror `static/mst_decoded/F_OVER_DRIVE_MST.ndjson` is byte-identical to that client file.
- Leader Skill table: `F_LEADER_SKILL_MST`, client file `Ver61_hJRV5oB0.dat` (token `hJRV5oB0`, key `XaFEuA43`; registry 61).
- libgame reads Overdrive at battle time from `OverDriveMstList::shared()`, looked up by `UnitInfoBase::getOverDriveMst` / `BattleUnit::getOverDriveMst`.
  That list is filled by `OverDriveMstResponse::readParam`, the parser `OverDriveMstList::createParser` makes.
  `OverDriveMstList::getMstFileName` returns `4vVe2hpL` and `getMstName` returns `F_OVER_DRIVE_MST`.
  `TitleScene::loadMstFile` builds the name `Ver<version>_<token>.dat` for each table and checks that local file.
  So battle reads the client file `files/mst/Ver4_4vVe2hpL.dat`. No libgame code was found that reads `mst_decoded/F_OVER_DRIVE_MST.ndjson`,
  and no fork server code reads it (the only server "overdrive" hit is a challenge log channel). The engine ndjson is the decoded mirror used by the offline tools.

## What the phone has
The phone copy in `/workspace/u22fix/od/base` (and `/workspace/u22fix/phone`, `/tmp/phone_base`) has:
- engine `mst_decoded/F_LEADER_SKILL_MST.ndjson` (357 rows), but
- no client `files/mst/Ver*_hJRV5oB0.dat`,
- no client `files/mst/Ver*_4vVe2hpL.dat`,
- no engine `mst_decoded/F_OVER_DRIVE_MST.ndjson`.

Re:BORN's own runs on that phone copy logged 3 skipped steps: client F_LEADER_SKILL_MST, client F_OVER_DRIVE_MST, engine F_OVER_DRIVE_MST
(`/workspace/u22fix/second.log`, `/workspace/u22fix/reg/r22.txt`). BetaBot's fake phone had the client OD file, so it saw only the engine OD skip.

So the engine file is not the only gap. The client Overdrive file, which battle actually reads, is missing too, and so is the client Leader Skill file.
Without `Ver4_4vVe2hpL.dat` the game has no Overdrive rows at all, for real Global units as well as Vision units.

## Why the pack cannot fix it
- Loader 17 never creates a missing table: `mergeLines` throws "game file not found".
- The loader rejects any pack line whose first id is not 77xxxxxxx ("pack line is outside the reserved ID range"), so the pack cannot carry the 158 real base rows.
- The u22 hotfix `seedEngineOverDrive` copies the phone's client OD file into the engine place, but returns without doing anything when the client file is also missing.

## Spec for Re:BORN's loader
When a pack has rows for one of these tables and the phone lacks the file, create the file from real Global base rows, record it in the receipt under `"created"`, and then merge the pack rows as usual. Remove must delete a file it created (the hotfix already does this for the engine OD file).

1. Client Overdrive file `files/mst/Ver4_4vVe2hpL.dat` missing:
   create it with the 158 real rows of `Ver4_4vVe2hpL.dat` (plain JSON, one row per line, trailing newline; sha256 of the box copy 9f4d4efd124b7e365639b18ec45343be50465930c379df0de509a78476a29049).
   Bundle those rows in the APK (for example `assets/vision/base/Ver4_4vVe2hpL.dat`). Do not take them from the pack.
2. Engine `exvius/data/static/mst_decoded/F_OVER_DRIVE_MST.ndjson` missing:
   if the client OD file exists (or was just created in step 1), copy it there. Run step 1 first, so the current hotfix then works.
3. Client Leader Skill file `files/mst/Ver61_hJRV5oB0.dat` missing:
   create it from the phone's own engine `mst_decoded/F_LEADER_SKILL_MST.ndjson` (357 rows, plain JSON, same fields `Uv6Rj1b0`, `SVT5aU9n`, `Ga5V42LZ`),
   leaving out rows whose id starts with 77. Do not use the older content-003 `Ver61_hJRV5oB0.dat` (258 rows): it lacks 99 Leader Skill rows the phone's engine copy has, and 1 row differs.
   The `/workspace/u22fix/od/enc-none` test (19:58) created exactly that 258-row file.
4. Do the same for any other table the phone keeps only as an engine copy. On this phone copy the client files are also missing for `F_EFFECT_MST` and `F_EFFECT_GROUP_MST`.
5. Order inside one install: create missing base files, then merge client tables, then merge engine tables.

Alternative if Re:BORN prefers: ship the base client files with the app's data install instead of creating them in the loader. The pack itself stays as it is.

## Needs a phone check
Whether the real phone creates these client files on its own at game start (the local engine can write missing native files on request) was not tested here.
After the fix, the install should log no skipped steps, and a Vision Overdrive should fire in battle.
