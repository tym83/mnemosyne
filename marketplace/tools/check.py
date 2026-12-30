#!/usr/bin/env python3
"""Checks of the mnemosyne catalog.

cozypkg validates the structure of the repository and the chart references of
the application definitions. This script checks what cozypkg does not look at:
the references inside the HelmReleases that our applications render, the schemas
next to the default values, the names that the charts share with the images and
the programs, and the versions that INSTALL.md tells people to install.

A check of a rule comes with a mutation: the rule is broken in a copy, and the
check has to notice.

    COZYPKG=/path/to/cozypkg check.py
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGES = pathlib.Path("repos/mnemosyne/packages")
COZYPKG = os.environ.get("COZYPKG") or shutil.which("cozypkg")
FIELDS = {"name", "ociRef", "version", "description", "homepage", "maintainer", "tags", "signing"}
APPS = ["mnemosyne", "mnemosyne-handbook", "mnemosyne-lab"]
SHARD = "sharding.fluxcd.io/key"
HOST = "mnemosyne.example.org"
failures: list[str] = []


def report(ok: bool, text: str) -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {text}")
    if not ok:
        failures.append(text)


def run(*args: str, cwd: pathlib.Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)


def render(chart: pathlib.Path, *sets: str) -> list[dict] | None:
    """The objects of a chart, or None when helm refuses the values."""
    flags = [f for s in sets for f in ("--set", s)]
    r = run("helm", "template", "mnemosyne-demo", str(chart), "--namespace", "tenant-demo", *flags)
    if r.returncode != 0:
        return None
    try:
        return [d for d in yaml.safe_load_all(r.stdout) if d]
    except yaml.YAMLError:
        return None


def of_kind(docs: list[dict] | None, kind: str) -> list[dict]:
    return [d for d in docs or [] if d["kind"] == kind]


def artifacts(tree: pathlib.Path) -> set[str]:
    source = yaml.safe_load((tree / "sources/mnemosyne.yaml").read_text(encoding="utf-8"))
    prefix = source["metadata"]["name"].replace(".", "-")
    return {f"{prefix}-{v['name']}-{c['name']}" for v in source["spec"]["variants"] for c in v["components"]}


def mutate(name: str, old: str, new: str, broken: Callable[[pathlib.Path], bool], text: str) -> None:
    """Replaces old by new in a copy of the packages; broken has to say yes."""
    with tempfile.TemporaryDirectory() as tmp:
        tree = pathlib.Path(tmp) / "packages"
        shutil.copytree(ROOT / PACKAGES, tree)
        file = tree / name
        before = file.read_text(encoding="utf-8")
        if old not in before:
            report(False, f"mutation: {name} has no {old!r}")
            return
        file.write_text(before.replace(old, new), encoding="utf-8")
        report(broken(tree), f"mutation: {text}")


def check_index() -> None:
    print("Index entry")
    entry = yaml.safe_load((ROOT / "index/mnemosyne.yaml").read_text(encoding="utf-8"))
    report(set(entry) == FIELDS, "has the eight fields of the index")
    report(entry["signing"]["identity"].endswith("/publish.yml@refs/heads/main"), "names the identity that publish.yml signs with")
    r = run(COZYPKG, "search", "--index", "index", "mnemosyne")
    report(r.returncode == 0 and "mnemosyne" in r.stdout, "cozypkg search finds it")
    with tempfile.TemporaryDirectory() as tmp:
        (pathlib.Path(tmp) / "t.yaml").write_text(yaml.safe_dump({**entry, "kind": "Image"}), encoding="utf-8")
        r = run(COZYPKG, "search", "--index", tmp)
        report(r.returncode != 0 or "unknown field" in r.stdout + r.stderr, "mutation: a ninth field is refused")


def valid(tree: pathlib.Path) -> bool:
    """Without errors and warnings.

    cozypkg skips an application definition that has "{{" in it, and ours name
    their Services with {{ .name }}, so it reads a copy with a name filled in.
    """
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp) / tree.name
        shutil.copytree(tree, copy)
        for file in copy.rglob("cozyrds/*.yaml"):
            file.write_text(file.read_text(encoding="utf-8").replace("{{ .name }}", "demo"), encoding="utf-8")
        r = run(COZYPKG, "validate", str(copy))
    return r.returncode == 0 and "0 error(s), 0 warning(s)" in r.stdout


def check_validate() -> None:
    print("cozypkg validate")
    report(valid(ROOT / "repos/mnemosyne"), "the repository in git")
    with tempfile.TemporaryDirectory() as tmp:
        r = run("tools/stage.sh", tmp)
        staged = pathlib.Path(tmp) / "mnemosyne"
        report(r.returncode == 0 and valid(staged), "the staged tree")
        report(valid(staged / "packages"), "the staged tree in the form of the artifact, without packages/")
        report(not any(p.is_symlink() for p in staged.rglob("*")), "the staged tree has no symlinks")
    mutate(
        "system/mnemosyne-rd/cozyrds/mnemosyne-lab.yaml", "mnemosyne-apps-default-mnemosyne-lab", "nonsense",
        lambda tree: not valid(tree), "a definition with a wrong chart reference is refused",
    )


def order(chart: pathlib.Path, **values: object) -> dict | None:
    """The HelmRelease of an order, or None when it is refused."""
    values = {"cluster": "apps", "ownerPublicKey": "0a" * 32, **values}
    r = subprocess.run(["helm", "template", "mnemosyne-demo", str(chart), "--namespace", "tenant-demo", "-f", "-"],
                       input=json.dumps(values), capture_output=True, text=True, check=False)
    return yaml.safe_load(r.stdout) if r.returncode == 0 else None


def accepted(tree: pathlib.Path, **values: object) -> list[dict] | None:
    """What the atelier's chart makes of the values of an order, or None when it refuses them."""
    release = order(tree / "apps/mnemosyne", **values)
    with tempfile.NamedTemporaryFile("w", suffix=".yaml") as f:
        yaml.safe_dump(release["spec"]["values"], f)
        f.flush()
        r = run("helm", "template", "mnemosyne-demo", str(tree / "system/mnemosyne-cluster"), "--namespace", "mnemosyne-demo", "-f", f.name,
                *(x for i in ("controller", "studio") for x in ("--set", f"addon.images.{i}.digest=sha256:{'0' * 64}")))
    return [d for d in yaml.safe_load_all(r.stdout) if d] if r.returncode == 0 else None


MODEL = {"api": "openai", "baseURL": "https://api.example.com/v1", "name": "m", "keySecret": "model-api"}


def dangling(tree: pathlib.Path) -> bool:
    return order(tree / "apps/mnemosyne")["spec"]["chartRef"]["name"] not in artifacts(tree)


def runtime(docs: list[dict]) -> dict:
    return next(d for d in of_kind(docs, "Atelier"))["spec"]["runtime"]


def check_order() -> None:
    print("An order of an atelier")
    tree = ROOT / PACKAGES
    chart = tree / "apps/mnemosyne"
    release = order(chart)
    report(not dangling(tree), "the chart it names is a component of this repository")
    mutate("apps/mnemosyne/values.yaml", "mnemosyne-apps-default", "mnemosyne-default", dangling, "a wrong prefix is noticed")
    report(release["metadata"]["labels"].get(SHARD) == "tenants", "its release goes to the controllers of tenants")
    report(release["spec"]["targetNamespace"] == "mnemosyne-demo", "every order has a namespace of its own")
    silent, thinking = accepted(tree), accepted(tree, model=MODEL)
    report(bool(silent) and runtime(silent)["mode"] == "chamber" and runtime(silent)["window"]["kind"] == "always", "without a model it lives a night a day")
    report(bool(thinking) and runtime(thinking)["mode"] == "API" and runtime(thinking)["window"]["kind"] == "continuous", "with one it lives in real time")
    inside = accepted(tree, model={**MODEL, "baseURL": "http://llm.ai.svc:8080/v1"})
    report(bool(inside) and runtime(inside)["mode"] == "background", "a model at the address of a Service is one inside the cluster")
    report("model-api" in json.dumps(thinking) and not any("secrets" in rule.get("resources", []) for d in thinking if d["kind"] in ("Role", "ClusterRole") for rule in d["rules"]),
           "the API key is a reference to a Secret, and nothing in the atelier may read Secrets")
    report(all(accepted(tree, gallery=g) for g in ({"host": "a.example.org"}, {"host": "a.example.org", "clusterIssuer": "le"})), "a host for the gallery makes an Ingress")
    for text, values in {
        "no cluster": {"cluster": ""}, "no public key": {"ownerPublicKey": ""}, "a key that is no key": {"ownerPublicKey": "owner.key"},
        "a model without an address": {"model": {"api": "openai", "name": "m"}}, "a budget without prices": {"model": {**MODEL, "budget": 5}},
        "a key among the values of the model": {"model": {**MODEL, "apiKey": "x"}}, "an address with a password": {"model": {**MODEL, "baseURL": "https://a:b@c/v1"}},
    }.items():
        report(order(chart, **values) is None, f"refuses {text}")


def check_schemas() -> None:
    print("Schemas")
    r = run(sys.executable, "tools/gen-appdefs.py", "--check")
    report(r.returncode == 0, "the application definitions match the charts")
    for app in APPS:
        chart = ROOT / PACKAGES / "apps" / app
        schema = json.loads((chart / "values.schema.json").read_text(encoding="utf-8"))
        values = yaml.safe_load((chart / "values.yaml").read_text(encoding="utf-8"))
        report(same_shape(schema, values), f"{app}: the schema has the keys and the defaults of values.yaml")
        needed = ["cluster=apps", "ownerPublicKey=" + "0a" * 32] if app == "mnemosyne" else []
        report(render(chart, *needed, "_cluster.solver=http01", "_namespace.host=x") is not None, f"{app}: accepts what the engine adds")
        report(render(chart, *needed, "host=https://x/", "gallery.host=https://x/") is None, f"{app}: refuses a host that is a URL")


def check_docs() -> None:
    print("Documents")
    version = yaml.safe_load((ROOT / "index/mnemosyne.yaml").read_text(encoding="utf-8"))["version"]
    text = (ROOT.parent / "INSTALL.md").read_text(encoding="utf-8")
    report(not stale(text, version), f"INSTALL.md installs {version}")
    report(stale(text.replace(version, "v9.9.9"), version), "mutation: another version in INSTALL.md is noticed")
    charts = [yaml.safe_load(p.read_text(encoding="utf-8"))["version"] for p in (ROOT / PACKAGES).glob("*/mnemosyne*/Chart.yaml") if p.parent.name != "mnemosyne-web"]
    report(len(charts) == 5 and {f"v{v}" for v in charts} == {version}, "all charts have the version of the index")


def stale(text: str, version: str) -> bool:
    """Whether a reference to our packages names another version than the index."""
    ours = re.findall(r"ghcr\.io/tym83/mnemosyne/catalog:(v?\d[\w.-]*)", text)
    ours += re.findall(r"tym83/mnemosyne@(v[\w.-]+)", text)
    ours += ["v" + v for v in re.findall(r"--version (\d[\w.-]*)", text)]
    return not ours or any(v != version for v in ours)


def same_shape(schema: dict, values: dict) -> bool:
    props = schema["properties"]
    if set(props) != set(values):
        return False
    for key, prop in props.items():
        if prop["type"] == "object":
            if not same_shape(prop, values[key]):
                return False
        elif key not in schema.get("required", []) and prop["default"] != values[key]:
            return False
    return True


def restricted(docs: list[dict]) -> bool:
    for d in of_kind(docs, "Deployment"):
        spec = d["spec"]["template"]["spec"]
        if not spec["securityContext"]["runAsNonRoot"] or spec["securityContext"]["seccompProfile"]["type"] != "RuntimeDefault":
            return False
        for c in spec["containers"] + spec.get("initContainers", []):
            s = c["securityContext"]
            if s["allowPrivilegeEscalation"] or s["capabilities"]["drop"] != ["ALL"]:
                return False
    return True


def check_access() -> None:
    print("Access")
    tree = ROOT / PACKAGES
    for app in ("mnemosyne-handbook", "mnemosyne-lab"):
        report(restricted(render(tree / "apps" / app) or []), f"{app}: its pods meet the restricted standard")
    for app in ("mnemosyne-handbook", "mnemosyne-lab"):
        chart = tree / "apps" / app
        report(not of_kind(render(chart), "Ingress"), f"{app}: no Ingress without a host")
        found = of_kind(render(chart, f"host={HOST}"), "Ingress")
        report(
            len(found) == 1 and found[0]["spec"]["tls"][0]["hosts"] == [HOST]
            and found[0]["metadata"]["annotations"]["nginx.ingress.kubernetes.io/ssl-redirect"] == "true",
            f"{app}: an Ingress for a host is HTTPS only",
        )


def main() -> int:
    if not COZYPKG:
        sys.exit("cozypkg is not in $PATH; set COZYPKG")
    for check in (check_index, check_validate, check_order, check_schemas, check_access, check_docs):
        check()
    print(f"\n{len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
