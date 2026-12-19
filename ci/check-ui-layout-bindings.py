"""Check that a presentation-only diff does not alter existing layout bindings."""
import argparse
from pathlib import PurePosixPath
import re
import subprocess
import xml.etree.ElementTree as ET


LAYOUT = re.compile(r"app/src/[^/]+/res/layout(?:-[^/]+)?/[^/]+\.xml")
INTERACTION = {
    "id", "layout", "onClick", "clickable", "longClickable", "enabled",
    "visibility", "inputType", "imeOptions", "maxLength", "menu", "checkable",
    "descendantFocusability", "singleSelection", "labelFor",
    "accessibilityTraversalBefore", "accessibilityTraversalAfter",
}


def signature(xml):
    def node(element):
        attrs = []
        for key, value in element.attrib.items():
            name = key.rsplit("}", 1)[-1]
            if (name in INTERACTION or name.startswith(("nextFocus", "focusable"))
                    or element.tag in {"variable", "import"} or value.startswith(("@{", "@={"))):
                attrs.append((key, value))
        return (element.tag, sorted(attrs), [node(child) for child in element])
    return node(ET.fromstring(xml))


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", help="Original git tree or commit")
    cli.add_argument("candidate", help="Proposed git tree or commit")
    args = cli.parse_args()
    base = git("rev-parse", "--verify", "--end-of-options", args.base + "^{tree}").decode().strip()
    candidate = git("rev-parse", "--verify", "--end-of-options", args.candidate + "^{tree}").decode().strip()
    touched = git("diff", "--no-renames", "--name-status", "-z", base, candidate, "--", "app/src")
    parts = touched.decode().rstrip("\0").split("\0") if touched else []
    count = 0
    failed = False
    for status, raw in zip(parts[::2], parts[1::2], strict=True):
        path = str(PurePosixPath(raw))
        if not LAYOUT.fullmatch(path) or status == "A":
            continue
        count += 1
        if status != "M" or signature(git("show", f"{base}:{path}")) != signature(git("show", f"{candidate}:{path}")):
            print(f"Existing layout hierarchy or interaction/binding changed: {path}")
            failed = True
    print(f"Compared {count} existing layout resource(s); behavior still requires runtime checks.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
