"""Compile changed Android XML resources from two exact Git trees; no linking."""
import argparse
import os
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import TemporaryDirectory


def git(*args):
    return subprocess.check_output(["git", *args])


def tree(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{tree}").decode().strip()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base")
    cli.add_argument("candidate")
    cli.add_argument("aapt2", type=Path)
    args = cli.parse_args()
    aapt2 = args.aapt2.resolve(strict=True)
    base, candidate = tree(args.base), tree(args.candidate)
    names = git("diff", "--no-renames", "--name-only", "-z", "--diff-filter=AMT",
                base, candidate, "--", "app/src").split(b"\0")
    count = 0
    with TemporaryDirectory(prefix="tv-ui-resources-") as temporary:
        for name in names:
            path = PurePosixPath(os.fsdecode(name))
            parts = path.parts
            if (len(parts) != 6 or parts[:2] != ("app", "src") or parts[3] != "res"
                    or ".." in parts or path.suffix != ".xml"):
                continue
            print(f"Compiling {path}", flush=True)
            # Same filenames in different flavors are compiled into separate directories.
            unit = Path(temporary) / str(count)
            source = unit / parts[4] / path.name
            source.parent.mkdir(parents=True)
            output = unit / "out"
            output.mkdir()
            source.write_bytes(git("show", f"{candidate}:{path}"))
            subprocess.run([str(aapt2), "compile", "-o", str(output), str(source)], check=True)
            count += 1
    print(f"Compiled {count} changed XML resource(s); resource linking and APK are not verified.")


if __name__ == "__main__":
    main()
