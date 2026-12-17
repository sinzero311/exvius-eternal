# Exvius Eternal

**Exvius Eternal** is a fan-made version of Final Fantasy Brave Exvius that plays offline on Android.

It is built on **[Elvlin's Exvius Offline](https://github.com/Elvlin/exvius-offline)** (v0.2.11, game data r54). Thank you, Elvlin, for the base game and all the work behind it. Exvius Eternal is its own app and installs next to Exvius Offline, so it does not replace it or touch its save.

## Features

- **Battle speed 1x / 3x / 5x.** In a battle, tap the game's own fast-forward button. One arrow is normal speed, two arrows is 3x, three arrows is 5x, and the next tap goes back to normal. The number on the button shows the real speed.
- **Whale mode.** One switch in Extras that gives you plenty of Lapis, gil and the other currencies, maxes your units' levels and stats, and adds strong Vision Cards and equipment. It never skips or unlocks story progress.
- **Vision Creation Station packs.** Install Vision Packs made with the Vision Creation Station to add custom units, their summon banners and their events. The creator and pack tools are in `vision-station/` and `vision-packs/`.
- **Vision raids.** Raid and Clash of Wills events that come with Vision Packs, with their own coins, coin summons and coin shops.
- **Extras on the title screen.** The Extras button shows only on the title screen, before you start playing, and hides once you are in the game.

The cartoon units in the Vision Packs come from a simple wish: "I LOVED 80s and 90s Saturday morning cartoons and miss characters like Voltron, Thundercats, GI Joe etc."

## Download

The Android app, **Exvius Eternal (u22).apk**, will be on the [Releases](https://github.com/sinzero311/exvius-eternal/releases) page.

## How to install on Android

1. Download **Exvius Eternal (u22).apk** from the Releases page and save it to your phone's **Download** folder.
2. Open your phone's **Files** app, go to **Download**, and tap **Exvius Eternal (u22).apk**.
3. If Android asks, allow **Install unknown apps** for the app you opened it from, then go back.
4. Tap **Install**. If you already have an older Exvius Eternal or Exvius Ultimate, Android says **Update**. Tap **Update**. Do not uninstall the old app first, or you will lose your save.
5. Open **Exvius Eternal** and wait for the title screen. To use a Vision Pack, tap **Extras** on the title screen, then **Install a pack**, and pick the pack's .zip file.
6. Never tap **Restore** or **Re-download Data** in the game's menus after an update. The update keeps your game data and save by itself.

Updating later works the same way: download the newer APK and tap **Update**.

## What's in this repository

| Folder | What it is |
| --- | --- |
| `base/` | Elvlin's Exvius Offline v0.2.11 source, unchanged (its old release APKs are not included). |
| `mod/` | The Exvius Eternal changes: the mod's Java code (speed, Whale, Vision loader, raids), build scripts and the icon art. |
| `vision-station/` | The Vision Creation Station creator (web page and local server) and its tools. |
| `vision-packs/` | Tools that build and check the combined Vision Pack, the Steamboat Pete raid builder, and a small sample pack. |
| `docs/` | Build notes and the Vision raid pack spec. |

### Building

The build scripts in `mod/` expect the decoded base APK in `work/dec/` (made with apktool from `base/release/exvius-offline-v0.2.11.apk`, which you can get from Elvlin's releases), a JDK, and the Android SDK build tools. They sign with **your own** signing key:

```
export EXVIUS_KEYSTORE_PASSWORD='your keystore password'
bash mod/build_u22.sh u22
```

No signing keys are included. An APK signed with a different key cannot update an existing install.

## Companion tool

**[Exvius Save Forge](https://github.com/sinzero311/exvius-save-forge)** is a visual save editor for Exvius Offline and Exvius Eternal.

## Disclaimer

Exvius Eternal is an unofficial, non-commercial fan project. It is not affiliated with, endorsed by or sponsored by Square Enix or gumi. Final Fantasy Brave Exvius and all related names, art and content belong to Square Enix and gumi.

The outside characters referenced by the Vision units and raids, such as Voltron, Thundercats, GI Joe, Popeye, Mickey Mouse and Winnie the Pooh, belong to their respective owners. This project is a non-commercial fan tribute and claims no rights to them.
