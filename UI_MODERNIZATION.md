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

## Full-player build inputs

The current Android UI check compiles changed XML independently of the full
APK build. On both flavors, [full assembly](https://github.com/Kahen/TV/actions/runs/50722999661/job/156519348256) reports missing MPV/FFmpeg archives and missing shared Media3 classes/resources. Leanback also fails binding for `exo_duration`. These failures are separate from the passing wallpaper, XML and layout-binding checks. Do not add stub resources or change playback engines to make assembly pass.

The official `FongMi/media` snapshots
[`2bc2078`](https://github.com/FongMi/media/tree/2bc207851df311340767e913931ca7b28cab1794)
and [`3c2cbe8`](https://github.com/FongMi/media/tree/3c2cbe8ac742c2fe15eff52f03eeb3b1b648848d)
both contain `exo_duration`, but a source-tree comparison against TV 5.9.3
found neither contains the current `BdjRuntime`, `MpvScriptClient`, or
`FfmpegMotionInterpolationController` sources. The older snapshots are
useful for tracing dependencies, not drop-in dependencies.

The public [5.9.5 update](https://github.com/FongMi/TV/commit/3eaf8c6a35558c797c7ac03dd5ca3d9275871de88)
still consumes local AARs and references `exo_duration` in the Leanback
layout. Both named player AARs are absent from that public app tree, so
this update is not a verified build-input source. Keep the 5.9.3 UI baseline.

Do not confuse this fork's `release` (from upstream `fongmi`) with the upstream [`release` source branch](https://github.com/FongMi/TV/commit/9d41f2e0c803c1ebf03e5b1fb6f9b0dd9245ac50). The latter uses the official AndroidX stack; its `PlayerManager` does not have this baseline's FFmpeg motion-interpolation controller. It has not been verified as an equivalent or cleanly buildable substitute. The upstream [5.9.7 release assets](https://github.com/FongMi/Release/releases/expanded_assets/5.9.7) are finished APKs, not the matching compile libraries.

The public [5.9.8 source snapshot](https://github.com/FongMi/TV/tree/9dfad58084acdb91f70ae00c2af5e6b3a867dade)
still imports the custom `androidx.media3.mpvplayer` APIs; its complete tree does
not contain either named player AAR. The public [Media3 tree checked with it](https://github.com/FongMi/media/tree/0c416cb8e89c2b861da849089b7a1281276bbe00)
does not contain the MPV player module or matching compiled AARs. The
[5.9.8 release files](https://github.com/FongMi/Release/releases/expanded_assets/5.9.8)
contain finished APKs, and the [separate module distribution](https://github.com/FongMi/Release/releases/expanded_assets/module)
offers runtime APKs/catalog data, not compile-time player AARs. This is a
dependency inventory, not a 5.9.8 build attempt. It does not unblock the
5.9.3 UI baseline.

The 5.9.3 Gradle configuration consumes local AAR inputs from `app/libs`.
For both ARM ABIs the native packaging validation explicitly requires
`lib-mpvplayer-release.aar` and `lib-decoder-ffmpeg-release.aar`. Supplying
those filenames alone does not prove that their Java APIs, resources, or
native ABI match. Before integrating any candidate inputs, verify provenance
and licenses, pin their hashes, check the expected classes/resources and
native libraries, and then run both flavor builds and playback checks.
Do not commit unverified archives or copy libraries out of an official APK
as a substitute for matching build inputs.

### Build versus distribution

For CI, assemble the Leanback and mobile debug variants, then verify each
of the four expected (flavor × ARM ABI) APKs using Android's APK signature
verifier. This does not install an APK or replace playback verification.
Run `python3 ci/check-player-inputs.py [directory]` against authorized
local AARs before attempting assembly. It reads archive tables and a small
sample of build markers only: required multipack entries and ELF headers for
both ARM ABIs, selected classes in `classes.jar`, and sampled Media3 resources in `R.txt`
(including `exo_duration`). Both flavors need the common Media3 classes and
UI resources even if the two native archives exist. This is not
proof of compatibility, licensing, exact Java signatures, ABI compatibility or linkage.
After staged inputs and the SDK/signing setup, start with the upstream tasks
`:app:verifyLeanbackDebugMpvNative` and `:app:verifyMobileDebugMpvNative` to
check ABI and dynamic linkage before both assemblies. CI reports the
preflight findings and still attempts the unchanged full build; a successful
static resource check is not a packaging pass.

Upstream Gradle's `exportLeanbackReleaseApks` and
`exportMobileReleaseApks` tasks copy already-built APKs into the local
`Release/apk` directory. The separate
[`FongMi/Release`](https://github.com/FongMi/Release) repository hosts
published binaries and runtime modules, not the app source or the AARs
required here. [`Kahen/Release`](https://github.com/Kahen/Release) is
already a fork of that distribution repository. No publication is part
of the UI check.

### Reproduce the static resource check

With Android SDK Build Tools 37 installed, run the same check used by CI:

```sh
python3 ci/check-ui-resources.py <original-tree> <candidate-tree> "$ANDROID_HOME/build-tools/37.0.0/aapt2"
python3 ci/check-ui-layout-bindings.py <original-tree> <candidate-tree>
```

Pass Git refs or exact tree IDs. For a local staged stack, `git write-tree`
prints the candidate tree. The XML compiler reads that exact revision, not
the editable working copy, and separates same-name resources in each flavor.
This check does not link resources, assemble an APK, or test interaction.

### Evidence order before handing off a candidate

| Gate | Required proof |
| --- | --- |
| Input provenance | Record authorized supplier, version, license, archive checksum, and target baseline; no signing secret or private archive in a commit. |
| Packaging | Both original Gradle flavor builds, all four expected ABI outputs, temporary signatures verified, exact tested revision recorded. |
| TV interaction | Owned fixture; remote focus, Back and focus restoration in home/search, episode selector, guide, player dialogs and settings. Includes default graphite and one original wallpaper. |
| Mobile interaction | Touch and back navigation, phone and tablet portrait/landscape, larger text, exiting overlays and preserving user settings. |
| Handoff | Private candidate artifacts only, tested revision and limitations attached. Static XML success alone is not a candidate. |
