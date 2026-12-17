# Exvius Eternal build notes

History of the Exvius Eternal builds. Built on Elvlin's Exvius Offline.

## What it is
Elvlin's Exvius Offline v0.2.11 (data r54), re-packaged as its own app:
- App name: Exvius Eternal. Package: io.github.sinzero311.exviusultimate. Own signing key (keys-private/).
- It installs NEXT TO Elvlin's app (package com.exvius.offline.test). It does not replace it and does not touch its save.
- Extras added: an "Extras" button (top right, on the TITLE SCREEN ONLY since u6; it is hidden as soon as the game is past the title screen) that opens "Game Settings":
  1. (u4) BATTLE SPEED note: the game's own fast-forward button in battle now goes 1x -> 3x -> 5x (see "Battle speed" below). The old global speed slider was removed.
  2. Infinite Lapis & Gil toggle.
  3. Full Whale Mode toggle (money + friend points + energy; never story progress).
  4. (u3) VISION CREATION STATION: "Install a pack" and "Open the creator" buttons (see the Vision section below).
- u14 installs OVER u2 to u11 (same signing key, same app). Your game data and save stay.
- New name from u11: the app is now called **Exvius Eternal**, with a silver EXVIUS ETERNAL icon and a start screen with the logo. It is the SAME app (same package, same signing key): installing it replaces Exvius Ultimate on your phone instead of adding a second app, and your save stays.

## Upgrading to u14 (dummy-proof)
u14 replaces u11 (u11 was never given to you). The Vision pack for u14 is "Vision Pack.zip": 9 units (Lion-O, Steamboat Mickey, Pooh Bear, Popeye, Voltron, Duke, Snake Eyes, Scarlett and Sgt. Slaughter), 9 summon banners and 4 boss events. Do these in order. Do not skip any.
1. Leave any battle and go to the game's home screen. Then close the game (swipe it away).
2. Copy TWO files to the phone (USB cable, or Google Drive then "Download"): "Exvius Eternal (u14).apk" and "Vision Pack.zip" (both are in the releases folder). Put both in the phone's Download folder.
3. Tap "Exvius Eternal (u14).apk" on the phone. If Android asks, allow "Install unknown apps" for the app you opened it from.
4. Android says "Do you want to update this app?" Tap UPDATE. It must say UPDATE. Do not uninstall the old app first. Your game data and save stay.
5. NEVER tap "Restore" or "Re-download Data" in the game's menus. The update keeps your game data and your save by itself.
6. Open Exvius Eternal and wait for the TITLE SCREEN. Do not tap the screen to start the game yet.
7. Install the pack: tap Extras > scroll to VISION CREATION STATION > tap "Install a pack" > tap the orange "Choose the pack file" button > tap "Vision Pack.zip" in Download.
8. If a WARNING card "Switch to a different pack" appears, read it before you tap anything. It names units or items your save owns that the new pack does not have. The app makes a copy of your save first. Tap "Switch anyway" to go on, or "Keep my current pack" to stop and ask me.
9. If the message says "This Vision Pack needs a newer Exvius Eternal. Please install the latest APK first.", the app on the phone is too old for this pack. Nothing was changed. Install the newest "Exvius Eternal" APK and try again.
10. Wait on the "Installing..." card (up to a minute or two), then tap "Close the game now". If the phone closes the game by itself while it says "Installing...", just open it again: it finishes or repairs the install by itself.
11. Open Exvius Eternal again and wait for the title screen. Tap Extras > VISION CREATION STATION > "See what happened". You should see a line "static_banner: 36 picture(s) in place" and the last line should read "Done: 126 steps, 0 skipped." If it says anything else, stop and send me that screen.
12. Tap Back, then tap the screen to start the game. Extras disappears; that is on purpose.
13. Follow DEVICE_TESTS-vision.md for the checks.
If something looks wrong, do NOT uninstall. Send the log from step 11 to Re:BORN.

## Upgrading from u3 to u8 (an old pack is installed, dummy-proof)
Do these in order. Do not skip any.
1. Leave any battle and go to the game's home screen. Then close the game (swipe it away).
2. Copy TWO files to the phone (USB cable, or Google Drive then "Download"): "Exvius Eternal (u14).apk" and the Vision pack "Vision Pack.zip" (both are in the releases folder). Put both in the phone's Download folder.
3. Tap "Exvius Eternal (u14).apk" on the phone. If Android asks, allow "Install unknown apps" for the app you opened it from.
4. Android says "Do you want to update this app?" Tap UPDATE (or "Install"). It must say UPDATE. Do not uninstall the old app first.
5. NEVER tap "Restore" or "Re-download Data" in the game's menus. The update keeps your game data and your save by itself. Those buttons would start the 25 GB download again.
6. Open Exvius Eternal and wait for the TITLE SCREEN (the picture with the game's logo). The "Extras" button shows in the top right corner only here. Do not tap the screen to start the game yet.
7. Install the new Vision pack. You must do this even though a pack is already installed: the older pack is wrong for this build. Tap Extras > scroll to VISION CREATION STATION > tap "Install a pack" > tap the orange "Choose the pack file" button > tap "Vision Pack.zip" in Download. If a WARNING card appears, read it (see step 8 of the u9/u10 upgrade above) before you tap "Switch anyway". Then wait on the "Installing..." card (up to a minute) > tap "Close the game now".
8. Open Exvius Eternal again and wait for the title screen. Tap Extras > VISION CREATION STATION > "See what happened". Near the end you should see a line "static_banner: 36 picture(s) in place" and the last line should read "Done: 126 steps, 0 skipped." If it says anything else, stop and send me that screen.
9. Now tap the screen to start the game. Extras disappears; that is on purpose. (To use Extras again, close the game, open it, and tap Extras on the title screen.)
10. Follow DEVICE_TESTS-vision.md for the checks.
If something looks wrong, do NOT uninstall. Send the log from step 8 to Re:BORN.

## Install (first time only, dummy-proof)
1. Copy "Exvius Eternal (u14).apk" to the phone (USB cable, or Google Drive).
2. Tap the file on the phone. If Android asks, allow "Install unknown apps" for the app you opened it from.
3. Open "Exvius Eternal" (the silver EXVIUS ETERNAL icon with the red crystal).
4. First launch downloads the game data. IT IS ABOUT 25 GB and needs about 30 GB free space. Elvlin's app already uses its own copy of that,
   so you need room for both. Use Wi-Fi and keep the phone plugged in. (Data is private to each app and cannot be shared between them.)

## Bring your Exvius Offline save over (export / import zip)
On the OLD app (Elvlin's Exvius Offline):
1. Open the game to the title screen.
2. Choose the save-management option (Manage saves) and pick Export.
3. The game says "Exported to Download/Exvius Saves/<name>.zip". Remember that name.
   (Known upstream bug #319: export may save an OLDER copy. Play one battle and wait a few seconds before exporting.)
On the NEW app (Exvius Eternal):
1. Finish the first-launch data download, get to the title screen.
2. Choose Manage saves, then Import, and pick that zip from Download/Exvius Saves/.
3. Confirm. Your units, items and progress are in the new app.
The old app and its save are left exactly as they were.
You can also edit the zip with Save Forge before importing.

## Using the extras
- Tap the Extras button (top right). Since u6 it shows on the title screen only.
- Battle speed: in a fight tap the fast-forward arrows button. 1 arrow = normal, 2 arrows = 3x, 3 arrows = 5x, tap again for normal. No restart.
- Infinite Lapis & Gil: turn on. The money is topped up every time the game starts (9,999,999 Lapis, 999,999,999 Gil).
  To get it right now: tap "Apply now (restarts the game)", confirm; the game fills the money, closes and reopens itself (u4). It cannot be done live, because the game keeps your save in memory and would overwrite the change.
- Full Whale Mode: same plus Friend Points (999,999) and Energy (999). It never skips or unlocks story.
- Your save is copied to campaign.json.ultimate.bak before every top-up.

## Vision Creation Station (new in u3)
Your own custom units, made in the creator on the PC, appear in the game. This is Vision Forge's creator plus a loader inside the app.
The loader NEVER edits or deletes the game's own rows. It only adds rows whose numbers start with 77 (units 777..., abilities 771..., spells 772...,
prisms 776..., banners 7770001+), and it keeps a copy of every game file it touches before the first change. If anything goes wrong, that step is
skipped and the game starts normally.

### Put a pack on the phone (dummy-proof)
1. On the PC, make your unit in the Vision Creation Station and save the pack. You get a .zip file.
2. Copy that .zip to the phone's Download folder (USB cable, or Google Drive then "Download").
3. Open Exvius Eternal and wait for the title screen. Tap Extras (top right; it shows on the title screen only). Scroll to VISION CREATION STATION.
4. Tap "Install a pack". Tap the orange "Choose the pack file" button. The phone opens in Download. Tap your .zip.
5. Wait on the "Installing..." card. The first time can take up to a minute. Do not leave the screen.
6. Tap "Close the game now". Open Exvius Eternal again. Your units are in the game.
The game has to have finished its normal first-launch data download first. If it has not, the pack waits and switches on after that.
Every time the game opens, the loader checks the pack again (takes a moment, changes nothing if it is already in place).
Installing a new pack replaces the old one. If your save already owns units or items of the pack that is installed now (cards included) and the new pack does not have them, the screen warns you first, in the same words as "Remove the pack", and "Keep my current pack" is the main button. "Remove the pack" (on the same screen) puts the game's files back as they were.
"See what happened" shows the log (file: files/exvius/vision/log.txt inside the app).

### Open the creator from the phone (optional)
The creator is a web page that runs on the PC (python3 server.py, port 8777). It listens on the PC only, so use ONE of these:
- USB way: plug the phone in, start the creator on the PC, on the PC run  adb reverse tcp:8777 tcp:8777  then tap "Open the creator" on the phone
  (address http://127.0.0.1:8777 is pre-filled).
- Wi-Fi way: needs the creator changed to share on your home network. Then type http://<PC address>:8777 in the Address box.
- No cable and no sharing? Skip this. Make the pack on the PC and use "Install a pack".
When the creator offers its pack for download inside the app, it is installed straight away.
(u3 allows plain http for this, since the creator has no https. The app only opens the address you typed.)

### What it changes (for the record)
- Client tables mst/Ver*_<token>.dat (units, limit bursts, abilities, spells, items, series, class-up, explain) and localized_texts/en (names, text).
- The engine's own copies exvius/data/static/mst_decoded and text_decoded.
- Art: added into a COPY of the newest Ver*_unit6_common.cpk (Elvlin's restore_jp_art target; existing members keep their bytes, sizes and IDs).
- Summon banner: added to exvius/data/static/client/game-assets.apk (summon index + banner json + banner art), listed in the "season4" group.
- Backups: exvius/vision/backups/ (about 300 MB; delete the folder only after "Remove the pack").

### Device-only questions (cannot be proven on a PC)
Does the unit library accept index 9000+? Does the merged unit CPK load and animate? Does the banner show and pull? Does the game's own
repair step ever undo the edits? See the numbered phone checks given with this build (DEVICE_TESTS-vision.md in this folder).

### Rebuild
mod/build_u11.sh (u4: same as build_u3.sh plus the libgame patch and the restart-helper manifest entry; compiles mod/src, builds the dex, repacks the decoded tree in work/dec, aligns, signs with the same key, verifies).
Tests on the PC: mod/test/run_fixture.sh (real data copies; install, rerun, remove, bad pack, out-of-range pack) and Cpk byte-equality vs Vision Forge's Python.

## Build notes (for maintenance)
- Base: Elvlin's prebuilt release APK (src/release/exvius-offline-v0.2.11.apk). The published source cannot rebuild it (see below).
- Repack: apktool 2.10 (tools/apktool.jar), manifest rename, added classes9.dex from mod/src, aligned, signed with keys-private/exvius-ultimate.jks.
- Mod source: mod/src/io/github/sinzero311/ultimate/*.java. Test stand-in (not shipped): mod/harness/.
- Speed (u4): mod/patch_lib.py makes a same-size patched copy of the ORIGINAL libgame.so (see "Battle speed" below). The u3 SpeedEngine (Unsafe write of the Scheduler time scale) is no longer started.
- Keep versionCode >= 9145 or the data check refuses the app.

## Why a rebuild from Elvlin's source is not possible here
- The v0.2.11 APK has no Python runtime and no Frida gadget inside, so the published Python server tree is not what it runs. Its engine is compiled
  into a modified libgame.so (Elvlin's source for that, "custom-engine", is not published).
- Elvlin's build script also needs the original Global v9.0.0 APK and Windows tools.


## u4 changes (what and why)

### Why the u3 speed slider did nothing (root cause)
Elvlin's engine speeds up the game by running the game's whole update step several times per frame, only in battle (his own hook in libgame.so, at 0x3f19194, repeats the update N-1 more times when a global "battle speed" number at 0x4710000 is 2 or more).
Our u3 slider instead changed the Cocos2d-x Scheduler "time scale" through sun.misc.Unsafe. On paper the addresses are right (Director slot 0x3efd320, scheduler +0xa0, timeScale +0x24, size 65,700,200 matches, lib is extracted so the file check passes), and it was confirmed on the S24 that it does nothing even after a restart, so it was either never writing (the write could not be proven on a PC; no log line was exposed on the phone) or FFBE's menus and animations advance per frame instead of per elapsed time, so scaling elapsed time is invisible. Because it could not be made certain and could not be tested on the phone, u4 drops it.

### Battle speed (u4)
- mod/patch_lib.py (run by build_u4.sh) writes a patched copy of the original libgame.so (same 65,700,200 bytes, original sha256 8ed3cada...). Two instructions are redirected into a 64-byte code cave in the zero padding after the second code segment (the segment's file/mem size grows by 0x48 so the cave is mapped).
  1. At 0x3f19440 (the repeat count N-1) the count becomes 2*(N-1): button values 1, 2, 3 now mean 1x, 3x, 5x.
  2. At 0x3f187ac (the small message digit) the digit shown is 2N-1, so the message says 1, 3, 5 (the real speed).
- The button's own arrow picture (1, 2, 3 arrows) is unchanged: rendered offline from the game's own drawing code on a PC to confirm. 4 and 5 arrows do not exist, so the speeds were mapped onto the three pictures that do.
- Works in battle only (that is where Elvlin's hook runs). Menus and the world map are not sped up.
- No restart is needed: it is just the button. There is now ONE speed control.

### Summon banner download error (u3 bug) and pinning
Cause: the game only serves banner pictures that are listed in assets/rules/assets/banner_art/index.json inside game-assets.apk (Elvlin's own test checks "name in index"). u3 added the Vision pictures to the zip but not to that list, so the summon list's picture download for banner 7770001 failed ("connection error", "error during download", back to title).
Fix (VisionLoader.mergeRules, u4):
- The pictures are added to banner_art/index.json (names are only kept if the file really exists in the zip and is a png).
- A banner row's pictures, animation name/file and button name are checked against files/names that real banners use. (u5: a banner whose own pictures are missing from the pack is REFUSED and logged, not shown with another banner's picture. See u5.)
- The banner is pinned first in the Permanent list (the default list the Summon screen opens on) and in Season 4, sorts first (disp_order 99,999,999) and sits on the first (Standard) tab instead of Limited.
- Tests: mod/test/run_fixture.sh now also runs mod/test/banner_check.py on the patched game-assets.apk, for a normal pack and for a pack whose pictures are missing.
- Still a device question: whether the real game accepts the new picture (the PC cannot run the game).

### Restart button (u4)
"Apply now (restarts the game)" fills money, then restarts the game by itself (RestartActivity in its own process; the "process phoenix" trick). Live apply is not possible, see above.

### Not done in u4
- Easier pack install (paste a link, or "Open with Exvius Eternal" for a zip): skipped. It needs a download path and a content-URI copy step that cannot be tested here; the existing picker still works. Suggested for u5.

## u5 changes (BetaBot's u4 review + Vision Forge's findings)
1. **Upgrade over u3 now repairs the Summon pictures (the blocker).** The receipt stamp now carries a loader version ("|L5"), and the banner step ALSO always re-checks that every picture of the pack is in banner_art/index.json and in game-assets.apk, that the banner is in the summon list without a "tab", and that it is first in Permanent and Season 4. If anything is missing it merges again. Proved on a PC copy of a u3-state phone (old loader leaves the pictures out, new loader changes the file and the pictures are present). A same-version safety-net case is also tested.
2. versionCode 9146, versionName offline.2.11-u5.
3. mod/test/run_fixture.sh takes the pack as its first argument and needs the pack path as its first argument.
4. This README's upgrade steps and DEVICE_TESTS-vision.md were rewritten as plain numbered steps.
5. "Apply now" is blocked during a battle. The app reads the game's own battle pointers (BattleDetector). If a battle is running it shows "A battle is running. Finish it or leave it first, then tap Apply now again." If it cannot tell, the confirm card still warns about unfinished battles.
6. Rolling save backups: the last 5 copies per save slot (files/exvius/state/ultimate-backups/, name = slot, time, reason). An identical save is not copied twice, so the automatic start-up top-up cannot push good copies out. The old single "campaign.json.ultimate.bak" is no longer used.
7. "Remove the pack" backs up the save first. If the save owns units from the pack the card says so in plain words ("The safe choice is to KEEP the pack"; Keep is the main button). The false "Your save is not touched" on remove is gone.
8. After "Apply now" the app waits (up to 8 s) until the game's save files have been quiet for 1.5 s, shows "Saving, then restarting...", and then restarts.
9. The panel screenshot is retaken with real data (screenshots/u5-panel-1.png).
Vision Forge items: (a) loose banner pictures: the pack's native/en/sd/static_banner/gacha/main|sub/ pictures are copied to files/en/sd/static_banner/gacha/main|sub/ (where the game keeps all real banners' pictures) AND listed in banner_art/index.json; Remove deletes them. (c) A banner without its own pictures is refused with a log line ("REFUSED") instead of silently getting a real banner's picture. Summon-art size fitting (cosmetic) was skipped. The pack's series is 11001 (FFBE); series 77701 is not touched.

### Not done in u5
- Easier pack install (paste a link / "Open with Exvius Eternal"): still not done, needs a device to test.

## u6 changes (BetaBot's u5 review + the owner's request)
1. Docs: the upgrade steps now say, with no "if", to install the new pack even though a pack is already installed. The expected log lines are the ones that pack really produces ("static_banner: 4 picture(s) in place", "Done: 53 steps, 0 skipped.").
2. SaveBackup: copy names carry milliseconds, and a new copy always gets a name newer than every existing one, so 7 backups inside one second keep the newest 5 (test added: T4 writes 8 saves back to back). The "identical to the newest copy" check now compares with the real newest copy.
3. Remove the pack: if the save backup fails it stops before changing anything and says "The Vision pack was NOT removed, because a copy of your save could not be made". The "A copy of your save was made first" line only shows after a real removal. (Test added.)
4. Apply now in battle: only a clear "no battle" answer lets it continue. A battle, a failed read or an unclear answer all give "Finish or leave the battle first...".
5. README points to DEVICE_TESTS-vision.md.
6. The Extras button is shown on the title screen only. It checks the game's top screen every 0.4 s (the game's own screen class name, "TitleScene"); on any other screen it hides itself and closes the settings sheet. Nothing else from the mod draws on the game screen (the speed digit in battle is the game's own button). If this phone does not allow reading the game's screen, the button shows for the first 60 seconds after the game opens and then hides for good.
Screenshots (PC emulator test stand-in, not the real game): screenshots/u6-title-extras-visible.png (title screen, Extras shown), screenshots/u6-during-play-nothing-shown.png (any other screen: Extras hidden and an open sheet closes itself), screenshots/u6-panel-1.png (the sheet, real pack data, "Everything was added").

## u7 changes (BetaBot's u6 suggestions)
1. **Extras fails safe.** If the game's screen cannot be read on this phone, Extras stays visible (like u5), the app stops trying for that launch, and an open sheet is never closed because of a failed read. Extras hides only after a successful read that says "not the title screen". If a good read already said "not the title screen" (you are playing), a single unreadable moment does not make it flash back. If "Apply now" cannot tell whether a battle is running, it no longer refuses: it asks once "Are you on the title screen?" (Extras only shows on the title screen). A battle that IS detected still blocks it ("Finish or leave the battle first...").
2. **Backups and the clock.** If the phone's clock goes backwards (summer-time change, manual change), a new backup is named after the newest existing copy plus a counter, so it is instant and still the newest. (Test: the newest copy is renamed to year 2099, then 7 backups: instant, newest kept, 5 kept.)
3. **Quiet in the background.** The Extras check pauses while the game is in the background, and the memory and /proc reads run on a helper thread, not the screen thread.
4. **Friendlier "Remove" abort.** If the save backup fails: "The Vision pack was NOT removed, because a copy of your save could not be made. Your game and save were not changed. Free some space on the phone and try again." No file path (the path stays in the log only).
Screenshot (PC emulator stand-in, unreadable-screen case): screenshots/u7-unreadable-apply-asks-title.png (Extras still visible and the sheet still open after a minute; Apply now asks "Are you on the title screen?").

## u8 changes
1. **New launcher icon.** The official red FFBE story crystal (the same art Exvius Save Forge uses, mod/icon/crystal-300.png, (c) Square Enix) with "EXVIUS ETERNAL" lettering in Cinzel (a free Trajan-style serif in the spirit of the Final Fantasy logo lettering; SIL Open Font License, mod/icon/OFL.txt), light text with a dark outline and shadow, on a dark navy background with a soft red glow made from the crystal's own shape. The crystal art is never scaled up (its largest size is 300 px tall; the biggest use in the icon is 176 px); only the background, glow and lettering are drawn fresh at each size. Made by mod/make_icon.py: legacy mipmaps (mdpi to xxxhdpi), round, and an adaptive icon (dark background layer + foreground layer, plus a round foreground a little smaller so it fits a circle). Previews: screenshots/u8-icon-preview.png (home-screen size) and screenshots/u8-icon-master.png (1024 px canvas; the icon is drawn at the largest size where the crystal is still 1:1).
2. **Backup names:** the counter is now -001, -002 ... (replaced, never appended again). Tested with 1010 backups after a future-dated copy: all succeed, names stay short, newest 5 kept.
3. **Extras comes back after about 3 s of failed reads in a row**, even if an earlier good read said "not the title screen". A good read resets this.
4. DEVICE_TESTS-vision.md has the line "If Extras is still there during play, tell me." File names in the docs are plain: "Exvius Ultimate (u10).apk" and "Vision Pack.zip" (copies in the releases folder).

## u9 changes (new test pack: TM + STM, from Vision Forge and BetaBot's review of build 153314)
1. **Equipment tables for the TM/STM.** VisionLoader-trust-items.patch applied: three more client tables are merged (F_EQUIP_ITEM_MST, F_EQUIP_ITEM_EXPLAIN_MST, F_MATERIA_MST), so the pack's TM and STM items exist on the client too. On u8 these two tables were skipped and the pack half-installed. With the new pack the log ends "Done: 53 steps, 0 skipped." The loader version is now 9, so a phone that took the half install is redone automatically (tested).
2. **Save backup when a pack is installed.** Same rolling last-5 copies and counter. If the copy cannot be made, the install stops before anything is replaced ("The pack was NOT installed, because a copy of your save could not be made...").
3. **Remove warning counts items too.** It now counts owned 776xxxxxx items (TM, STM, awakening items, gear) as well as units, in plain words.
4. **Old pack's leftover text lines are cleaned.** When an upgrade drops a file (the new pack has no unit affinity/evolution/fusion text), the old lines of the previous pack are taken out of those game files too. Only when every other step worked. The game's own lines stay byte for byte and Remove still restores the original files (tested).
5. Everything else from u8 is unchanged (red crystal icon, Extras on the title screen only, 1x/3x/5x speed).

## u10 changes (Vision Forge's category patch and BetaBot's u9 nits)
1. **"Player Created" category.** VisionLoader-player-category.patch applied: the loader now also merges the game's unit category table (F_UNIT_SUB_CATEGORY_MST, client token jqv20D3o), so a pack can add the category "Player Created" (id 770800001). The loader version is now 10, so a u9-era install is redone on the first start and the table lands. Test (Vision Forge's phase3/test/player_category_test.sh with its "Category Check Pack.zip"): 37 steps, 0 skipped, run 2 changes nothing, Remove puts every file back byte for byte. Without the patch the same pack gives "37 steps, 1 skipped".
2. **README:** the first-install step now describes the red crystal EXVIUS ETERNAL icon (it said "blue icon with a gold lightning bolt").
3. **Remove warning names the items from the installed pack** (read from the pack's own item name files), for example the TM and STM item names. Nothing is hard-coded now. If the pack has no names, the names are left out.
4. **Icon:** the main adaptive icon now uses the same 84% layout as the round one, so circle and teardrop launchers no longer clip the lettering (it fits inside the 66dp safe zone apart from the faint glow). New monochrome layer (flat crystal + lettering silhouette, in mipmap-anydpi-v33) so Android 13+ "Themed icons" colours it. The crystal is still never upscaled (largest source 176 px high; mipmaps only downscale it). Previews: screenshots/u10-icon-preview.png, u10-icon-master.png, u10-icon-themed-preview.png.
5. Everything else from u9 is unchanged.

## u11 changes (BetaBot's Lion-O review, nv-extras patch, u10 nits)
1. **"Choose a different pack" now warns.** Before another pack replaces the installed one, the loader looks at your save. If it owns units or items (TM, STM, gear, materia, Vision Cards) of the CURRENT pack that the NEW pack does not carry, a WARNING card names them and says the game may show blanks, crash or lose them. "Keep my current pack" is the main button; "Switch anyway" saves a copy of your save first (last 5 kept) and then switches. A newer copy of the same pack (an upgrade) shows no warning. The in-game creator's download path asks the same question.
2. **Kill-safe installs (BLOCKER fix).** VisionLoader-nv-extras.patch is in (encrypted NV / Vision Card client tables, card art). Killing the game at any moment of an install can no longer double the encrypted rows: (a) the pack's encrypted rows have fixed bytes, so they are taken back out whenever the saved original of a table is made, and (b) every file swap is written ahead in receipt.json (which is now saved all-or-nothing). The same write-ahead makes Remove correct after a kill for the card art, unit art and game-assets.apk. mod/test/run_killtest.sh kills the loader at EVERY file operation (490 for Lion-O) and checks no doubling and a byte-identical Remove.
3. **Switching packs cleans up.** The previous pack's encrypted EX / card rows (recorded in the receipt) and its card art, unit art or banner list (when the new pack does not use that file) are taken out again.
4. **Remove / switch warning counts Vision Cards** (F_VISION_CARD_MST ids like 776000205) with their names read from the pack.
5. **Nits from the u10 review:** the upgrade steps above (no needless pack install for u9/u10 users); the Remove warning reads the save ONCE, off the screen thread, behind a short "Checking your save" card; Category Check Pack.zip re-numbered so it no longer collides with the earlier test pack (test-packs/Category Check Pack.zip).
6. **NV summon cards (VisionLoader-nv-cards.patch).** A pack that ships rules/nv_vision_cards.json now has its Vision units' entries put into the game's own NV card list inside game-assets.apk, so a summoned NV unit comes with its Vision Card. The early test packs do not ship this file, so nothing changes for them.
7. **Crash recovery during a pack switch, then Remove (BetaBot's combined review).** If the game was killed in the middle of a switch and you then pressed Remove: the old pack's banner could stay in game-assets.apk, 7 game tables came back with their Windows line ends (CRLF) turned into plain ones, and 81 saved copies (*.orig) stayed in exvius/vision/backups. Now: the loader also remembers what a file looked like just before each change, so it still knows the file is ours after a kill; saved copies keep every byte (CRLF too); and Remove deletes the saved copies, the backups folder and any half-written file when it is done.
8. Loader version 12 (a u10 install is checked again on first start; for the earlier test pack nothing changes).

## u14 changes (Vision loader 14, for the 9-unit Vision Pack)
1. **Boss events (VisionLoader-boss-events.patch, loader 13).** The pack's boss events are added: event areas, quests, challenges, enemy AI and bestiary rows, enemy art (monster1b_common CPK), the battle bundles and event tiles. The 4 events go at the TOP of the event list.
2. **Lion Trials switches (VisionLoader-trial-switches.patch, loader 14).** The quest-unlock switches (F_SWITCH_MST) for the Lion Trials are added, so only Red is open at first and each clear opens the next lion.
3. **Newer-pack check.** If a pack's manifest says "min_loader" higher than this app's loader (14), the pack is refused before anything is changed, with the message "This Vision Pack needs a newer Exvius Eternal. Please install the latest APK first." A pack without "min_loader" installs as before.
4. **Lost receipt during an upgrade.** If receipt.json is lost while a new pack replaces an old one, and you then press Remove, the old pack's art could stay in the unit and Vision Card art files, and its banners in game-assets.apk. The saved original copies are now kept when the receipt is gone, so Remove puts the originals back.
5. Kept from u11 (not shipped): Remove also deletes a leftover receipt.json.part.

## u17 changes (versionCode 9156, offline.2.11-u17, built by mod/build_u17.sh)
- EVENTS opens on the Permanent tab, where the game already lists every Vision event (area 773xxxxxx) first. Before the game reads a save, the app sets the tab the save remembers ("event_archive") to "permanent". It does this only when the installed Vision Pack has boss events, and it changes nothing else in the save (mod/src/.../vision/EventsTab.java, called before SaveGuard). The tabs, labels and look are the game's own. Other tabs work as before. A tab picked during play lasts until the next app start.
- New icon and logo, option C (mod/icon-art/eternal-C): launcher icons (legacy, round, adaptive, themed) and the start screen logo. The game's own title screen inside the game was never changed and still is not.
- Bug report names now include seconds: "Exvius Eternal bug report 2026-12-16 090512.zip".
- Nothing else changed: the game files, libgame.so patch, classes8 (u16 Save Log ZIP fix) and Vision loader 14 are the same as u16.

## u18 (offline.2.11-u18, versionCode 9157, loader 15)
- Whale toggle: maxes Lapis, gil, friend points, energy, Red Star Quartz, Log Quartz and Star Quartz. Every owned unit goes to max level with full pots and doors, and you get the 20 strongest Vision Cards at max level. It only ever raises values, makes a backup first and goes through the save guard. Turning it on asks to restart, because the save is only applied while the game is closed. Turning it off takes nothing away.
- Vortex: the filter is set once to "All Events" (u17 forced "Permanent", which hides every Story Event), then the owner's own choice is kept. A "Vision Events" tile is added first on the Event tab (loader writes event_banner_tree.json, and Remove restores it byte-exact).
- Extras: shows only on the title screen (the old 3-second re-show fallback is gone).
- Startup Early Bird pop-up: untouched (on hold by the owner's request).
- Parked: Vision raid, coins and exchange shop.

## u19 (offline.2.11-u19, versionCode 9158)
- Whale: the EXP table is now built into the app (WhaleExp), because the phone has no F_UNIT_EXP_PATTERN_MST. A missing table is logged as "Whale WARNING".
- Whale: 2 copies of every Vision Card at max level, and 2 of every equipment item. The lists are built into the app (WhaleLists). Pack 776 cards and equipment are added only when the installed pack put them in the phone's tables. Dummy/unreleased rows are left out.
- Whale: every raid coin, ticket, coupon and quartz (currency-like items, kind 20) and every important item (kind 23: tickets, coins, licenses, passes, restores) is raised to its own max.
- Everything only ever goes up, and a rerun changes nothing.

## u20 (offline.2.11-u20, versionCode 9159)
- Whale: every kind-20 item (5,217 in the game, plus the installed pack's 776 items) is raised to its own max, which is always 99 or more. This covers materials, potions, awakening, enhancement, esper and crafting items, fragments and prisms. u19 only maxed the 2,389 currency-like ones. The item list is built into the app (WhaleLists.ALL_ITEMS).

## u21 (offline.2.11-u21, versionCode 9160, loader 16)
- Vision raids: a pack (min_loader 16) can add raid rows and milestones, a raid coin item, a coin summon banner and an exchange shop with buy limits. See docs/VISION-RAID-PACK-SPEC.md, which has the format and progress notes. The raid is a Vision event, so it shows in the Vortex "Vision Events" tile. Remove is byte-exact. u18-u20 (loader 15) refuse these packs.
- Test fixture: /workspace/u21/make_raid_fixture.py builds "/workspace/u21/Raid Test Pack.zip" (no test-fixture unit).
- Everything from u20 is kept (Whale, Vision Events tile, Extras title-only).
