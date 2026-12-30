"""Writes the licences of the installed Python packages into a directory:

    licenses.py <directory>

One line for each package in packages.tsv, and beside it the licence files the
package came with. A package that names no licence stops the build.
"""
import importlib.metadata
import pathlib
import re
import sys


def licence(meta) -> str:
    named = meta.get("License-Expression") or ""
    if not named:
        named = "; ".join(c.split(" :: ")[-1] for c in meta.get_all("Classifier") or [] if c.startswith("License ::"))
    if not named:
        named = (meta.get("License") or "").strip().split("\n")[0]
    return named


def main() -> None:
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True)
    rows, unknown = [], []
    for dist in sorted(importlib.metadata.distributions(), key=lambda d: d.metadata["Name"].lower()):
        name, named = dist.metadata["Name"], licence(dist.metadata)
        rows.append(f"{name}\t{dist.version}\t{named}")
        if not named:
            unknown.append(name)
        for file in dist.files or []:
            if re.search(r"(^|/)(licen[cs]e|copying|notice)[^/]*$", str(file), re.I) and not str(file).endswith(".py"):
                source = pathlib.Path(dist.locate_file(file))
                if source.is_file():
                    target = out / name / str(file).replace("/", "__").replace("..", "")
                    target.parent.mkdir(exist_ok=True)
                    target.write_bytes(source.read_bytes())
    (out / "packages.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))
    if unknown:
        sys.exit(f"no licence is named by: {', '.join(unknown)}")


if __name__ == "__main__":
    main()
