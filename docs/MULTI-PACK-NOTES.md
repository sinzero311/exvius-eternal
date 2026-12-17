# Holding more than one Vision pack at once: what it would take (written for u11)

Status: NOT built. u11 ships the "Switch to a different pack" warning instead (see README-ULTIMATE.md, u11 changes, item 1).
Vision Forge plans ONE combined pack (several units), which avoids all of this. Build multi-pack only if that plan changes.

## Why it is big (what the loader assumes today)
1. **One pack, one receipt.** exvius/vision/pack.zip and one receipt.json. "Install" replaces pack.zip; "Remove" deletes it.
2. **Rows belong to "the pack" by ID range, not by pack.** mergeLines() takes out EVERY 77x row of a table and adds the pack's rows. A second pack would erase the first pack's rows from every shared table (units, abilities, items, text...).
3. **Art files are rebuilt from the game's original + this pack's art** (Cpk.merge from the .orig copy, the same for the summon list in game-assets.apk). A second pack would wipe the first pack's art and banner.
4. **One backup per game file** (backups/<file>.orig = the game's own copy, taken once). Removing one pack must not put that copy back while the other pack still needs the file.
5. **Loose banner pictures, stamps ("fresh"), encrypted-row records and the loader version stamp are all per phone, not per pack.**

## What multi-pack needs
1. **Storage:** exvius/vision/packs/<pack id>/pack.zip + its own receipt.json (written, stamps, enc rows, loose pictures), plus an install-order list. Pack id = a hash of the manifest (or the file name chosen by the player).
2. **A different merge model.** Safest: the wanted state of every touched file = the game's original (the existing .orig copy) + the rows/art/banners of every installed pack in install order, rebuilt from scratch on each change. Remove(A) = delete A from the set, then rebuild only the files A touched from the remaining packs; a file no pack needs any more is restored from its .orig byte for byte (this keeps today's "Remove is byte-identical" promise).
   - Rows: strip by the PACK'S OWN id set (its rows are known from its tables), not by "all 77x".
   - Text: same, by key. Encrypted rows: by the exact recorded lines (the bytes are fixed, u11 already records them per file).
   - Art: the CPK and game-assets rebuilds take the union of all packs' files.
   - Summon list: union of banners; the "pinned first" rule needs a stable order between packs (install order, newest first).
3. **Conflict check at install time.** Refuse (plain words) if two packs define the same id with different rows or the same banner id. Identical rows are fine and are shared (e.g. the "Player Created" category 770800001 appears in both packs; it must be kept while ANY pack that carries it is installed).
4. **UI:** "Installed packs" list with one Remove per pack and one "Add another pack"; the owned-content warning already exists per pack (SaveBackup.ownedExcept) and would be asked per pack. Status text per pack.
5. **Kill safety:** the u11 write-ahead receipt and the test/run_killtest.sh sweep must be extended to: install A, install B, remove A, remove B, in both orders, killing at every file operation.
6. **Migration:** a u11 phone has one pack.zip; on first start move it to packs/<id>/ and split the receipt. A bug here could strand the current install, so it needs its own kill sweep.

## Estimate
About 2 to 3 working days of loader work plus 1 day of test building and one phone round trip. Medium-high risk, because every file merge changes, and the current single-pack path has been proven on the owner's phone through u3 to u10.
## Recommendation
Ship the warning (done in u11) and have Vision Forge ship the combined pack. If separate packs are wanted later, build multi-pack in its own build (u12+) with BetaBot reviewing the migration first.
