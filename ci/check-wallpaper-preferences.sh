#!/usr/bin/env bash
# Host-side check of real Setting.java against an in-memory preference store.
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cat > "$work/Prefers.java" <<'JAVA'
package com.github.catvod.utils;
import java.util.HashMap;
import java.util.Map;
public class Prefers {
    private static final Map<String, Object> values = new HashMap<>();
    public static int getInt(String key, int fallback) { return (Integer) values.getOrDefault(key, fallback); }
    public static int getInt(String key) { return getInt(key, 0); }
    public static String getString(String key) { return (String) values.getOrDefault(key, ""); }
    public static boolean getBoolean(String key) { return getBoolean(key, false); }
    public static boolean getBoolean(String key, boolean fallback) { return (Boolean) values.getOrDefault(key, fallback); }
    public static void put(String key, Object value) { values.put(key, value); }
}
JAVA
cat > "$work/R.java" <<'JAVA'
package com.fongmi.android.tv;
public class R {
    public static class string { public static final int setting_on = 1, setting_off = 2; }
}
JAVA
cat > "$work/ResUtil.java" <<'JAVA'
package com.fongmi.android.tv.utils;
public class ResUtil { public static String getString(int id) { return ""; } }
JAVA
cat > "$work/WallpaperTest.java" <<'JAVA'
import com.fongmi.android.tv.setting.Setting;
import com.github.catvod.utils.Prefers;
public class WallpaperTest {
    public static void main(String[] args) {
        assert Setting.getWall() == 5 : "first-run default";
        assert Setting.getThemeColor() == -1 : "unchanged no-override preference";
        for (int i = 0; i < 5; i++) {
            Prefers.put("wall", i);
            assert Setting.getWall() == i : "stored legacy wallpaper " + i;
        }
        for (int type = 0; type <= 2; type++) {
            Setting.putWall(0);
            Setting.putWallType(type);
            assert Setting.getWall() == 0 && Setting.getWallType() == type : "custom wallpaper " + type;
        }
        Setting.putWallColor(0xFF738ED8);
        Setting.putThemeColor(0);
        assert Setting.getDynamicColor() == 0xFF738ED8 : "automatic palette";
        Setting.putThemeColor(0xFF40C090);
        for (int i = 1; i <= 5; i++) {
            Setting.cycleBuiltInWall();
            assert Setting.getWall() == i && Setting.getWallType() == 0 : "cycle slot " + i;
        }
        Setting.cycleBuiltInWall();
        assert Setting.getWall() == 1 && Setting.getDynamicColor() == 0xFF40C090 : "wrap and explicit theme";
    }
}
JAVA
javac --release 21 -d "$work" "$work"/*.java app/src/main/java/com/fongmi/android/tv/setting/Setting.java
java -ea -cp "$work" WallpaperTest
echo 'Wallpaper defaults, legacy IDs, custom types, cycling and explicit/auto themes passed.'
