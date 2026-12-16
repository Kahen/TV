# TV UI modernization

Baseline: Android TV and mobile 5.9.3 from the fork's release branch. This
initiative is presentation-only. Keep all actions and settings reachable.
Do not change playback engines, site/Spider contracts, data/storage, native
modules, network behavior, settings keys, or release signing.

## Stages

1. **Foundation:** graphite and muted blue; consistent surface, type,
   spacing, shape, focus and error states. Preserve the four original
   wallpapers, chosen wallpaper IDs, and custom still/GIF/video and mobile
   automatic/explicit theme options. New graphite wallpaper is ID 5; custom
   still/GIF/video handling is not redesigned.
2. **TV (leanback):** home, search, details and episode choices, live
   guide and channel lists, player overlays and settings. Preserve directional
   focus order, focus return after closing panels, Back and long-press.
   Use clear outline/contrast; avoid expensive wallpaper effects on TV boxes.
3. **Phone/tablet (mobile):** apply the same visual language while keeping
   touch targets, portrait/landscape and tablet layouts native. Preserve
   theme/appearance controls, player gestures and every settings entry.
4. **Regression/candidate:** audit every action/route and settings entry
   across both flavors, including edge screens, empty/loading/error states
   and selected/disabled/focused states. Check screenshots and emulator
   flows at TV 720p/1080p and phone/tablet sizes, in Chinese and English.
   Validate D-pad and touch, larger text, player/episode switching, search,
   live/guide, subtitle/audio/danmaku controls, preferences and return focus.
   Exercise playback using owned fixtures only.

## Acceptance

Primary references: the old and new screenshots, both flavor build evidence,
interaction checklist, and an installable test candidate if the toolchain
supports it. Android SDK 37, JDK 21, local signing setup and runtime inputs
must be verified first. Use a test signature only for internal candidates;
never claim a candidate can overwrite an official APK signed by another key.
Merge independently verified UI pull requests after review and checks. Owner
acceptance is for the completed candidate, not a code merge gate. Do not
publish APKs automatically. New features belong to separate work after this UI pass.
