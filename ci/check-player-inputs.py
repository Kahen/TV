"""Read-only first pass over trusted local upstream build inputs, not a build."""
import argparse
import io
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile


ABIS = ("arm64-v8a", "armeabi-v7a")
NATIVE = {
    "lib-mpvplayer-release.aar": ("libmpv.so", "libplayer.so", "libc++_shared.so"),
    "lib-decoder-ffmpeg-release.aar": ("libffmpeg.so", "libffmpegJNI.so"),
}
CLASSES = {
    "androidx/media3/mpvplayer/MpvLibrary.class",
    "androidx/media3/mpvplayer/MpvScriptClient.class",
    "androidx/media3/exoplayer/iso/BdjRuntime.class",
    "androidx/media3/decoder/ffmpeg/FfmpegMotionInterpolationController.class",
}


def check(root):
    missing = set(CLASSES)
    duration = False
    errors = []
    archives = {path.name: path for path in root.glob("*.aar") if path.is_file() and not path.is_symlink()}
    for path, libs in NATIVE.items():
        if path not in archives:
            errors.append(f"{path}: archive missing")
    for name, path in sorted(archives.items()):
        try:
            with ZipFile(path) as aar:
                entries = aar.infolist()
                for abi in ABIS:
                    for lib in NATIVE.get(name, ()):
                        member = f"jni/{abi}/{lib}"
                        sizes = [item.file_size for item in entries if item.filename == member]
                        if len(sizes) != 1 or not 0 < sizes[0] <= 128 * 1024 * 1024:
                            errors.append(f"{name}: missing, duplicate, or invalid {member}")
                for item in entries:
                    if item.filename == "R.txt" and item.file_size <= 8 * 1024 * 1024:
                        duration |= any(re.match(rb"^int\s+id\s+exo_duration(?:\s|$)", line)
                                        for line in aar.read(item).splitlines())
                    if item.filename == "classes.jar" and 0 < item.file_size <= 64 * 1024 * 1024:
                        with ZipFile(io.BytesIO(aar.read(item))) as jar:
                            missing.difference_update(jar.namelist())
        except (OSError, ValueError, BadZipFile, RuntimeError, NotImplementedError) as exc:
            errors.append(f"{name}: could not inspect archives ({type(exc).__name__})")
    errors.extend(f"Local classes.jar marker not found: {name}" for name in sorted(missing))
    if not duration:
        errors.append("Local R.txt marker not found: id exo_duration")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("app/libs"))
    parser.add_argument("--report-only", action="store_true", help="Keep the actual Gradle build running after findings")
    args = parser.parse_args()
    errors = check(args.directory)
    for error in errors:
        print(error)
    if not errors:
        print("Sampled class, resource, and native-entry markers found; ABI and build not verified.")
    return int(bool(errors) and not args.report_only)


if __name__ == "__main__":
    raise SystemExit(main())
