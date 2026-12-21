"""Read-only first pass over trusted local upstream build inputs, not a build."""
import argparse
import io
from pathlib import Path
from zipfile import BadZipFile, ZipFile


# ELF class, e_machine, and minimum header length for each Android ABI.
ABI_HEADERS = {
    "arm64-v8a": (2, 183, 64),  # ELF64 / EM_AARCH64
    "armeabi-v7a": (1, 40, 52),  # ELF32 / EM_ARM
}
NATIVE = {
    "lib-mpvplayer-release.aar": ("libmpv.so", "libplayer.so", "libc++_shared.so"),
    "lib-decoder-ffmpeg-release.aar": ("libffmpeg.so", "libffmpegJNI.so"),
}
CLASSES = {
    "androidx/media3/common/MediaItem.class",
    "androidx/media3/mpvplayer/MpvLibrary.class",
    "androidx/media3/mpvplayer/MpvScriptClient.class",
    "androidx/media3/exoplayer/iso/BdjRuntime.class",
    "androidx/media3/decoder/ffmpeg/FfmpegMotionInterpolationController.class",
}

RESOURCES = {
    (b"id", b"exo_duration"),
    (b"id", b"exo_progress"),
    (b"attr", b"resize_mode"),
    (b"attr", b"use_artwork"),
    (b"attr", b"use_controller"),
    (b"attr", b"keep_content_on_player_reset"),
    (b"drawable", b"media3_icon_heart_filled"),
    (b"drawable", b"exo_ic_play_circle_filled"),
}


def matching_shared_object_header(header, abi):
    elf_class, machine, header_size = ABI_HEADERS[abi]
    return (
        len(header) >= header_size
        and header[:7] == b"\x7fELF" + bytes((elf_class, 1, 1))  # Little endian, current version.
        and int.from_bytes(header[16:18], "little") == 3  # ET_DYN
        and int.from_bytes(header[18:20], "little") == machine
    )


def check(root):
    missing = set(CLASSES)
    resources = set(RESOURCES)
    errors = []
    archives = {path.name: path for path in root.glob("*.aar") if path.is_file() and not path.is_symlink()}
    for path, libs in NATIVE.items():
        if path not in archives:
            errors.append(f"{path}: archive missing")
    for name, path in sorted(archives.items()):
        try:
            with ZipFile(path) as aar:
                entries = aar.infolist()
                for abi in ABI_HEADERS:
                    for lib in NATIVE.get(name, ()):
                        member = f"jni/{abi}/{lib}"
                        matches = [item for item in entries if item.filename == member]
                        if len(matches) != 1 or not 0 < matches[0].file_size <= 128 * 1024 * 1024:
                            errors.append(f"{name}: missing, duplicate, or invalid {member}")
                            continue
                        # Sample only the ELF header. Do not extract or execute any library.
                        with aar.open(matches[0]) as binary:
                            if not matching_shared_object_header(binary.read(64), abi):
                                errors.append(f"{name}: {member} is not an ELF shared object for {abi}")
                for item in entries:
                    if item.filename == "R.txt" and item.file_size <= 8 * 1024 * 1024:
                        for line in aar.read(item).splitlines():
                            fields = line.split()
                            if len(fields) == 4 and fields[0] == b"int":
                                resources.discard((fields[1], fields[2]))
                    if item.filename == "classes.jar" and 0 < item.file_size <= 64 * 1024 * 1024:
                        with ZipFile(io.BytesIO(aar.read(item))) as jar:
                            missing.difference_update(jar.namelist())
        except (OSError, ValueError, BadZipFile, RuntimeError, NotImplementedError) as exc:
            errors.append(f"{name}: could not inspect archives ({type(exc).__name__})")
    errors.extend(f"Local classes.jar marker not found: {name}" for name in sorted(missing))
    errors.extend(f"Local R.txt marker not found: {kind.decode()} {name.decode()}"
                  for kind, name in sorted(resources))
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
        print("Sampled class, resource, and native-entry markers found; linkage and build not verified.")
    return int(bool(errors) and not args.report_only)


if __name__ == "__main__":
    raise SystemExit(main())
