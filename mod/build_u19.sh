# Exvius Eternal (u19): u18 plus Whale fixes (built-in EXP table, 2 of every Vision Card and equipment, all tickets/coins/currency items). Never prints the key password.
# Exvius Eternal (u18). Same as u17 plus: Whale Mode maxes money, quartz, units and Vision Cards; Vortex Vision Events tile; Events filter fixed once to All Events; Extras only on the title screen; save guard fixes; Vision loader 15. Rebuilds the mod dex, the UI harness (test only) and the signed Exvius Ultimate APK. Never prints the key password.
set -e; export PATH=/workspace/android/jdk/bin:$PATH
SDK=/workspace/android/sdk; BT=$SDK/build-tools/35.0.0; AJ=$SDK/platforms/android-35/android.jar
FK=/workspace/ffbe-fork; M=$FK/mod; VER="$1"; [ -z "$VER" ] && VER=u19
rm -rf /tmp/mc && mkdir -p /tmp/mc $M/dex && javac --release 8 -Xlint:-options -d /tmp/mc -cp $AJ $(find $M/src -name "*.java") 2>&1 | grep -v "^Note" || true
rm -f $M/dex/classes.dex; $BT/d8 --release --min-api 24 --lib $AJ --output $M/dex $(find /tmp/mc -name "*.class")
# harness (test only)
rm -rf /tmp/hc /tmp/hb && mkdir -p /tmp/hc /tmp/hb
javac --release 8 -Xlint:-options -d /tmp/hc -cp $AJ:/tmp/mc $M/harness/src/io/github/sinzero311/ultimate/harness/HarnessActivity.java
sed 's#<activity android:name=".HarnessActivity"#<activity android:name="io.github.sinzero311.ultimate.PackPickerActivity" android:exported="true" android:theme="@android:style/Theme.Material.NoActionBar"/><activity android:name="io.github.sinzero311.ultimate.CreatorActivity" android:exported="true" android:theme="@android:style/Theme.Material.NoActionBar" android:windowSoftInputMode="adjustResize"/><activity android:name=".HarnessActivity"#; s#<application #<application android:usesCleartextTraffic="true" #; s#<uses-sdk#<uses-permission android:name="android.permission.INTERNET"/><uses-sdk#' $M/harness/AndroidManifest.xml > /tmp/hb/AndroidManifest.xml
$BT/d8 --release --min-api 24 --lib $AJ --output /tmp/hb $(find /tmp/mc /tmp/hc -name "*.class")
$BT/aapt2 link --manifest /tmp/hb/AndroidManifest.xml -I $AJ -o /tmp/hb/h.unsigned.apk
python3 -c "
import zipfile; z=zipfile.ZipFile('/tmp/hb/h.unsigned.apk','a'); z.write('/tmp/hb/classes.dex','classes.dex'); z.close()"
$BT/zipalign -f 4 /tmp/hb/h.unsigned.apk /tmp/hb/h.aligned.apk
PW="${EXVIUS_KEYSTORE_PASSWORD:?Set EXVIUS_KEYSTORE_PASSWORD to your private signing-key password}"
$BT/apksigner sign --ks $FK/keys-private/exvius-ultimate.jks --ks-key-alias exvius-ultimate --ks-pass env:EXVIUS_KEYSTORE_PASSWORD --out $M/harness/harness.apk /tmp/hb/h.aligned.apk
# the real app
# u11: battle fast-forward 1x/3x/5x (patched copy of the ORIGINAL libgame.so, same size) and the restart helper activity
unzip -p $FK/src/release/exvius-offline-v0.2.11.apk lib/arm64-v8a/libgame.so > /tmp/libgame.orig.so
python3 $M/patch_lib.py /tmp/libgame.orig.so $FK/work/dec/lib/arm64-v8a/libgame.so
grep -q 'ultimate.RestartActivity' $FK/work/dec/AndroidManifest.xml || sed -i 's#<activity android:configChanges="keyboardHidden|orientation|screenSize" android:exported="false" android:name="io.github.sinzero311.ultimate.PackPickerActivity"#<activity android:excludeFromRecents="true" android:exported="false" android:name="io.github.sinzero311.ultimate.RestartActivity" android:process=":ultrestart" android:taskAffinity="" android:theme="@android:style/Theme.Translucent.NoTitleBar"/>\n        &#' $FK/work/dec/AndroidManifest.xml
cp $M/dex/classes.dex $FK/work/dec/classes9.dex
# u11: launcher icon = the official red FFBE crystal + EXVIUS / ULTIMATE lettering (mod/make_icon.py writes the mipmaps and the adaptive-icon xml)
python3 $M/make_icon_eternal.py "${ICON_ART:-/workspace/ffbe-fork/mod/icon-art/eternal-C}" --res $FK/work/dec/res --no-preview
# u11: EXVIUS ETERNAL branding (the owner's final art): app name, start screen with the logo. Package id and signing key stay the same, so it updates in place.
sed -i 's#<string name="app_name">[^<]*</string>#<string name="app_name">Exvius Eternal</string>#' $FK/work/dec/res/values/strings.xml
sed -i 's#android:label="Exvius Ultimate"#android:label="Exvius Eternal"#g' $FK/work/dec/AndroidManifest.xml
grep -q 'name="EternalStart"' $FK/work/dec/res/values/styles.xml || sed -i 's#</resources>#    <style name="EternalStart" parent="@android:style/Theme.Material.NoActionBar">\n        <item name="android:windowBackground">@drawable/eternal_splash</item>\n    </style>\n</resources>#' $FK/work/dec/res/values/styles.xml
python3 - $FK/work/dec/AndroidManifest.xml <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
el = re.search(r'<activity[^>]*android:name="com\.exvius\.local\.DataDownloadActivity"[^>]*>', s).group(0)
open(p, 'w').write(s.replace(el, re.sub(r'android:theme="[^"]*"', 'android:theme="@style/EternalStart"', el)))
PY
sed -i 's#android:icon="@drawable/ultimate_icon"#android:icon="@mipmap/ic_launcher_ultimate" android:roundIcon="@mipmap/ic_launcher_ultimate_round"#g' $FK/work/dec/AndroidManifest.xml
# u16: Save Log ZIP always writes a fresh report with a plain unique name (patched com.exvius.local.BugReportActivity in classes8)
cp $M/patched/classes8-u16.dex $FK/work/dec/classes8.dex
cd $FK/work/dec; sed -i "s/versionName: .*/versionName: offline.2.11-$VER/" apktool.yml; sed -i "s/versionCode: .*/versionCode: 9158/" apktool.yml
java -jar $FK/tools/apktool.jar b -o $FK/work/unsigned3.apk . 2>&1 | tail -1
rm -f $FK/work/aligned3.apk; $BT/zipalign -P 16 -f 4 $FK/work/unsigned3.apk $FK/work/aligned3.apk
$BT/apksigner sign --ks $FK/keys-private/exvius-ultimate.jks --ks-key-alias exvius-ultimate --ks-pass env:EXVIUS_KEYSTORE_PASSWORD --out $FK/releases/exvius-ultimate-v0.2.11-$VER.apk $FK/work/aligned3.apk
$BT/apksigner verify $FK/releases/exvius-ultimate-v0.2.11-$VER.apk && echo "signature OK"
sha256sum $FK/releases/exvius-ultimate-v0.2.11-$VER.apk
cp $FK/releases/exvius-ultimate-v0.2.11-$VER.apk "$FK/releases/Exvius Eternal ($VER).apk"
