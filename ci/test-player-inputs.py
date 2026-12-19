"""Read-only fixture tests; marker bytes are not executable code or real libraries."""
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


CHECKER = Path(__file__).with_name("check-player-inputs.py")
MPV = "lib-mpvplayer-release.aar"
FFMPEG = "lib-decoder-ffmpeg-release.aar"
CLASSES = (
    "androidx/media3/common/MediaItem.class",
    "androidx/media3/mpvplayer/MpvLibrary.class",
    "androidx/media3/mpvplayer/MpvScriptClient.class",
    "androidx/media3/exoplayer/iso/BdjRuntime.class",
    "androidx/media3/decoder/ffmpeg/FfmpegMotionInterpolationController.class",
)

RESOURCE_NAMES = (
    "id exo_duration", "id exo_progress",
    "attr resize_mode", "attr use_artwork", "attr use_controller", "attr keep_content_on_player_reset",
    "drawable media3_icon_heart_filled", "drawable exo_ic_play_circle_filled",
)


class PlayerInputChecks(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def fixture(self, *, skip="", resources=RESOURCE_NAMES, classes=CLASSES):
        nested = io.BytesIO()
        with ZipFile(nested, "w") as jar:
            for entry in classes:
                jar.writestr(entry, b"test marker")
        for name, libraries in (
            (MPV, ("libmpv.so", "libplayer.so", "libc++_shared.so")),
            (FFMPEG, ("libffmpeg.so", "libffmpegJNI.so")),
        ):
            with ZipFile(self.root / name, "w") as aar:
                for abi in ("arm64-v8a", "armeabi-v7a"):
                    for library in libraries:
                        path = f"jni/{abi}/{library}"
                        if path != skip:
                            aar.writestr(path, b"test marker")
                if name == MPV:
                    aar.writestr("classes.jar", nested.getvalue())
                    aar.writestr("R.txt", "".join(f"int {marker} 0x7f000001\n" for marker in resources))

    def check(self, *args):
        return subprocess.run(
            [sys.executable, str(CHECKER), str(self.root), *args],
            capture_output=True, text=True, check=False, timeout=10
        )

    def test_complete_markers_are_not_a_verified_build(self):
        self.fixture()
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ABI and build not verified", result.stdout)

    def test_missing_32_bit_entry_fails_even_when_64_bit_entry_exists(self):
        entry = "jni/armeabi-v7a/libmpv.so"
        self.fixture(skip=entry)
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(entry, result.stdout)

    def test_exact_class_and_resource_are_required(self):
        self.fixture(resources=("id exo_duration_extra",) + RESOURCE_NAMES[1:], classes=CLASSES[:-1])
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(CLASSES[-1], result.stdout)
        self.assertIn("marker not found: id exo_duration", result.stdout)

    def test_named_native_archives_do_not_replace_common_and_ui_media3(self):
        self.fixture(resources=("id exo_duration", "attr exo_progress"), classes=CLASSES[1:])
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("androidx/media3/common/MediaItem.class", result.stdout)
        self.assertIn("Local R.txt marker not found: id exo_progress", result.stdout)
        self.assertIn("Local R.txt marker not found: drawable media3_icon_heart_filled", result.stdout)
        self.assertNotIn("archive missing", result.stdout)

    def test_corrupt_archive_reports_finding_in_both_modes(self):
        self.fixture()
        (self.root / FFMPEG).write_bytes(b"not a zip")
        strict = self.check()
        diagnostic = self.check("--report-only")
        self.assertEqual(strict.returncode, 1, strict.stdout + strict.stderr)
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stdout + diagnostic.stderr)
        self.assertEqual(strict.stdout, diagnostic.stdout)
        self.assertIn(f"{FFMPEG}: could not inspect archives (BadZipFile)", strict.stdout)


if __name__ == "__main__":
    unittest.main()
