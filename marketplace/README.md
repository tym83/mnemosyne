# The Cozystack catalog of Mnemosyne

[Русская версия](README.ru.md)

Cozystack is a platform for building clouds, and its tenants order applications from a catalog. This directory adds Mnemosyne to it. To install, read [INSTALL.md](../INSTALL.md); this page is for working on the catalog.

| Path | What |
|---|---|
| `repos/mnemosyne/packages` | What is published: the charts, the application definitions, and the list of both (`sources/mnemosyne.yaml`) |
| `repos/mnemosyne/packages/system/mnemosyne-cluster` | A link to [charts/mnemosyne](../charts/mnemosyne/README.md), the chart of the atelier itself |
| `images/` | The public images: `controller`, `studio`, and `site` with the handbook and the labs. [THIRD_PARTY.md](images/THIRD_PARTY.md) lists what they contain |
| `labs/` | The browser labs. `engine.py` runs the project's own weaving and restore in Pyodide, on scores that `scores.py` composes when the site is built |
| `site/` | Makes the handbook from the documents of this repository |
| `index/mnemosyne.yaml` | The entry for the community index |
| `tests/` | `e2e.sh` orders an atelier in kind and restores from its works, `schools.py` records all schools, `model.py` stands in for a language model |
| `tools/` | The commands below |

An order installs the atelier into a Kubernetes cluster of the tenant and not into the tenant itself. The atelier backs up a whole cluster, and it needs type definitions, a priority class and the right to read all namespaces, none of which a tenant has in the cluster of the platform.

`packaging/cozystack` has an earlier application that an administrator builds into a platform. It is called `Mnemosyne` too, so do not install both in one platform.

`make gen` writes the application definitions from each chart's `values.schema.json` and logo. `make check` renders the charts, runs `cozypkg validate`, compares what is written in two places, and breaks each of the checked rules on purpose to see the check fail. It needs Helm, PyYAML and `cozypkg`, which `tools/cozypkg.sh <directory>` downloads.

The images build on one another, from the root of the repository:

```bash
R=ghcr.io/tym83/mnemosyne
docker build -f marketplace/images/controller/Containerfile -t $R/controller:dev .
docker build -f marketplace/images/studio/Containerfile --build-arg CONTROLLER=$R/controller:dev -t $R/studio:dev .
docker build -f marketplace/images/site/Containerfile --build-arg CONTROLLER=$R/controller:dev -t $R/site:dev .
```

With them, `tests/e2e.sh <name of a kind cluster> <name of a registry container>` makes that cluster and that registry and tries everything that [INSTALL.md](../INSTALL.md) promises. The tests in `labs/tests` give each lab wrong answers first and then the right one. `SITE` is the address of a site, or a directory with its files:

```bash
cd marketplace/labs/tests && pnpm install && pnpm exec playwright install chromium && SITE=<site> pnpm test
```

The workflow `catalog.yml` does all of this for every pull request.

## Release

1. Set the version in `index/mnemosyne.yaml`, `INSTALL.md`, `INSTALL.ru.md` and the `Chart.yaml` of each chart. `make check` compares all but `INSTALL.ru.md`.
2. Merge, and push the tag.
3. Run `gh workflow run publish.yml --ref main -f version=v0.3.1`. It builds the images, publishes and signs them, the catalog and the charts, and checks that everything can be downloaded without an account.

GitHub makes a new package private. The last step fails until the packages are made public, which can be done only in their settings on the web; then run the failed job again.

`images.yaml` builds other images, `ghcr.io/tym83/mnemosyne-controller` and `mnemosyne-studio`, which are private and carry the whole instrument bank. Nothing here changes them.
