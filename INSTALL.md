# Install Mnemosyne

[Русская версия](INSTALL.ru.md)

Mnemosyne is an atelier that lives in a Kubernetes cluster. It composes music and
writes prose, and hides an encrypted backup of the cluster in what it makes. The
gallery shows the works. When the cluster is gone, `mnemo` raises its objects
again from the works that are left.

## What you will get

| Application | What it does | Cozystack | Any Kubernetes | Your own computer |
| --- | --- | --- | --- | --- |
| Mnemosyne | The atelier with its gallery and the backup in the works | yes, in a Kubernetes cluster ordered there | yes, with Helm | yes, in kind |
| Mnemosyne Handbook | The documentation as a site | yes | yes, with Helm | yes, in kind |
| Mnemosyne Lab | Four exercises with the backup, in the browser | yes | yes, with Helm | yes, in kind |
| `mnemo` | Makes the keys and restores a cluster from the works | no, it is a program | no, it is a program | yes |

The images exist for amd64 and arm64.

### With and without a language model

The atelier needs no model. Without one, 28 schools of composition write the
music by rule, the backup is complete and can be restored, and nothing is called
outside the cluster. Writers need a model: without one they are born and live, but
leave no texts. The works have numbers for titles.

With a model of your own, creators choose their ideas, sketch, doubt and start
again, writers write, critics review, and a chronicler tells their lives. You
give the address of an API and a Secret with its key, and you pay the provider.
[What a model costs](#what-a-model-costs) tells what to expect. The backup is never
sent to a model.

### How soon the backup is complete

The state of the cluster is spread over many works, and a backup can be restored
once enough of them exist. An atelier without a model has one night a day, so a
new one first rehearses: it lives 150 nights in a row, which takes a few minutes.
The gallery says which nights those were. For the 240 objects of a new cluster,
150 nights are enough. A state twice as large needs twice as many. Two settings
make it smaller: `snapshotNamespace` backs up a single namespace, and the type
definitions of operators are left out unless you ask for them.

The backup holds the objects of the Kubernetes API that the
[inventory](README.md#what-is-backed-up) lists. It never holds Secrets, unless
you switch that on, nor the contents of volumes.

## Your keys

Everything starts on your own computer. `mnemo` needs Python, which
[uv](https://docs.astral.sh/uv/getting-started/installation/) downloads if it is
missing:

```bash
uv tool install --python 3.12 git+https://github.com/tym83/mnemosyne@v0.3.0
mnemo keys new --output ./mnemosyne-keys
```

The second command prints a line of JSON. Its `ownerPublic`, 64 hexadecimal
digits, is your public key, and the atelier needs it.

**`mnemosyne-keys/owner.key` is the only thing that opens the backup. Keep a copy
of it outside of your computer, and never put it into a cluster.** Nobody can
restore a backup whose owner key is lost, neither the atelier nor the authors of
Mnemosyne. If you lose it, install a new atelier with a new public key while the
cluster still runs.

`mnemosyne-keys/atelier.key` is a key for the cluster. You do not need it here:
the chart makes one there, in the Secret `<release>-atelier-key`. The works name
its public half, so losing it does not harm the backup.

## In Cozystack

[Cozystack](https://cozystack.io) is a platform for building clouds. Its
administrator connects catalogs of applications, and its tenants order from
them.

### Prerequisites

- Cozystack 1.7.1 or later. Earlier versions cannot connect a catalog this way.
- To connect the catalog, a kubeconfig of the platform's administrator. To order
  from it, the kubeconfig of a tenant, or the role `super-admin` in it. The role
  `admin` covers only the applications that come with Cozystack.
- For Mnemosyne, a Kubernetes cluster ordered in the same tenant, with 1 CPU and
  2 GiB of memory free on its nodes, and a default storage class. The atelier is
  installed into that cluster and backs it up. The handbook and the lab run in the
  tenant itself and need 16 MiB each.

### Get cozypkg and flux

You need `cozypkg`, the package tool of Cozystack, and the `flux` command line
tool, which `cozypkg` runs to download the catalog. Take `cozypkg` from the
latest Cozystack release even if your platform is older. The commands put both
programs into `~/.local/bin`.

On Linux (for an ARM machine, set `ARCH=arm64`):

```bash
ARCH=amd64
mkdir -p ~/.local/bin && cd "$(mktemp -d)"
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-linux-$ARCH.tar.gz
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-checksums.txt
sha256sum --check --ignore-missing cozypkg-checksums.txt
tar -xzf cozypkg-linux-$ARCH.tar.gz -C ~/.local/bin cozypkg
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_linux_$ARCH.tar.gz
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_checksums.txt
sha256sum --check --ignore-missing flux_2.10.2_checksums.txt
tar -xzf flux_2.10.2_linux_$ARCH.tar.gz -C ~/.local/bin flux
cd - && export PATH="$HOME/.local/bin:$PATH"
```

On macOS (for an Intel Mac, set `ARCH=amd64`):

```bash
ARCH=arm64
mkdir -p ~/.local/bin && cd "$(mktemp -d)"
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-darwin-$ARCH.tar.gz
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-checksums.txt
shasum -a 256 --check --ignore-missing cozypkg-checksums.txt
tar -xzf cozypkg-darwin-$ARCH.tar.gz -C ~/.local/bin cozypkg
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_darwin_$ARCH.tar.gz
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_checksums.txt
shasum -a 256 --check --ignore-missing flux_2.10.2_checksums.txt
tar -xzf flux_2.10.2_darwin_$ARCH.tar.gz -C ~/.local/bin flux
cd - && export PATH="$HOME/.local/bin:$PATH"
```

Each check has to print `OK`. Then `cozypkg --version` prints
`cozypkg version v1.8.1`, and `flux --version` prints `flux version 2.10.2`.

### Connect the catalog (administrator)

Do this once for the whole platform, with the kubeconfig of its administrator:

```bash
cozypkg tap oci://ghcr.io/tym83/mnemosyne/catalog:v0.3.0
```

The platform now knows the catalog, but tenants do not see it yet. A `Package`
offers its applications to them:

```bash
kubectl apply -f - <<EOF
apiVersion: cozystack.io/v1alpha1
kind: Package
metadata:
  name: mnemosyne.apps
spec:
  variant: default
EOF
kubectl wait package/mnemosyne.apps --for=condition=Ready --timeout=5m
```

The API server of Cozystack then restarts to learn the new kinds, which takes up
to three minutes. Wait until it lists them and the restart is over:

```bash
until kubectl api-resources --api-group=apps.cozystack.io 2>/dev/null | grep mnemosyne; do sleep 5; done
kubectl -n cozy-system rollout status deployment/cozystack-api
```

**Do not press Enter through the questions of `cozypkg add`.** The output of
`tap` suggests `cozypkg add mnemosyne.apps`, which creates the same `Package`. In
v1.8.1 it can first ask for a variant of platform packages that the catalog does
not need, such as `cozystack.keycloak`, and Enter installs them. If you see such
a question, press Ctrl-C: nothing is created until the last one is answered.
Then use the manifest.

`tap` verifies a signature only when it is told whose it has to be, with the flags
`--certificate-identity` and `--certificate-oidc-issuer`. The catalog is signed by
the workflow that built it, and
[cosign](https://docs.sigstore.dev/cosign/system_config/installation/) verifies
that before you connect it:

```bash
cosign verify ghcr.io/tym83/mnemosyne/catalog:v0.3.0 \
  --certificate-identity https://github.com/tym83/mnemosyne/.github/workflows/publish.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

### Order an atelier (tenant)

In the dashboard, open the marketplace of your tenant and choose Mnemosyne in the
category Art and Culture. The same with a manifest, for a tenant called `example`
with a Kubernetes cluster called `apps`:

```bash
kubectl apply -f - <<EOF
apiVersion: apps.cozystack.io/v1alpha1
kind: Mnemosyne
metadata:
  name: demo
  namespace: tenant-example
spec:
  cluster: apps
  ownerPublicKey: <ownerPublic, printed by mnemo keys new>
EOF
kubectl -n tenant-example wait mnemosynes/demo --for=condition=Ready --timeout=10m
```

Everything of this atelier is in the namespace `mnemosyne-demo` of the cluster
`apps`. Take the kubeconfig of that cluster to look at it:

```bash
kubectl -n tenant-example get tenantsecret kubernetes-apps-admin-kubeconfig \
  -o go-template='{{index .data "super-admin.conf" | base64decode}}' > apps.kubeconfig
export KUBECONFIG=$PWD/apps.kubeconfig
kubectl -n mnemosyne-demo get ateliers,pods
```

You are the administrator of that cluster, so [Look at the
works](#look-at-the-works), [Use a model](#use-a-model) and
[Restore](#restore-a-cluster) work in it as they are written below, with the
release and the namespace `mnemosyne-demo`.

The other fields of the order:

| Field | What it does |
| --- | --- |
| `snapshotNamespace` | Backs up one namespace instead of the whole cluster |
| `customResourceDefinitions` | Backs up the type definitions of operators too |
| `size`, `storageClass` | The volume with the works, 20 GiB by default |
| `sound` | Records finished music as MP3, on by default. Without it the scores stay, and the gallery still plays them in the browser |
| `rehearsalNights` | Nights lived in a row at the start without a model, 150 by default |
| `suspend` | Stops composing. The gallery stays |
| `model` | Your language model, see [Use a model](#use-a-model) |
| `gallery.host`, `gallery.ingressClass`, `gallery.clusterIssuer` | An Ingress for the gallery in the ordered cluster, which needs an ingress controller there |

### Order the handbook and the lab (tenant)

```bash
kubectl apply -f - <<EOF
apiVersion: apps.cozystack.io/v1alpha1
kind: MnemosyneHandbook
metadata:
  name: demo
  namespace: tenant-example
spec: {}
---
apiVersion: apps.cozystack.io/v1alpha1
kind: MnemosyneLab
metadata:
  name: demo
  namespace: tenant-example
spec: {}
EOF
kubectl -n tenant-example get mnemosynehandbooks,mnemosynelabs
```

Give a site a name of its own, which has to point to the ingress of your tenant.
The administrator knows which names do:

```bash
kubectl -n tenant-example patch mnemosynelabs demo --type merge -p '{"spec":{"host":"lab.example.org"}}'
```

The site is then at `https://lab.example.org`. Without a name, only an
administrator of the platform can look at a site, because the roles of a tenant
do not include port forwarding:

```bash
kubectl -n tenant-example port-forward service/mnemosyne-lab-demo 8080:80
```

The page is then at <http://localhost:8080/labs/>. The Service of the handbook is
`mnemosyne-handbook-demo`.

### Remove from Cozystack

Tenants delete their orders first:

```bash
kubectl -n tenant-example delete mnemosynes demo
kubectl -n tenant-example delete mnemosynehandbooks demo
kubectl -n tenant-example delete mnemosynelabs demo
```

The works stay in the ordered cluster: the volume, the records and the key of the
atelier are kept, and an order with the same name continues that atelier. To
delete them too, follow [Remove with Helm](#remove-with-helm) below with the namespace
`mnemosyne-demo` in that cluster.

Then the administrator removes the package and disconnects the catalog.
`cozypkg del` asks for a confirmation:

```bash
cozypkg del mnemosyne.apps
cozypkg untap mnemosyne.apps
```

## On any Kubernetes

You need `kubectl`, [Helm](https://helm.sh/docs/intro/install/) 3.8 or later, and
a cluster of version 1.29 or later with a default storage class. Cozystack and
Flux are not needed.

### Install an atelier

Put your public key into `atelier.yaml`:

```yaml
addon:
  enabled: true
  key:
    generate: true
    ownerPublic: "<ownerPublic, printed by mnemo keys new>"
  window: {kind: always}
  rehearsalNights: 150
  includeCRDs: false
  gallery: {enabled: true, refreshSeconds: 300}
```

```bash
helm install atelier oci://ghcr.io/tym83/mnemosyne/charts/mnemosyne --version 0.3.0 \
  --namespace mnemosyne --create-namespace --values atelier.yaml
kubectl -n mnemosyne get ateliers,pods
```

The chart reads the objects of the whole cluster, except Secrets, and therefore
needs the rights of a cluster administrator to install. All its settings are in
the [chart's README](charts/mnemosyne/README.md).

### Look at the works

The first pod rehearses. Follow it, with your names in place of `mnemosyne` and
`atelier`:

```bash
kubectl -n mnemosyne wait pod -l mnemosyne.art/job --for=condition=Ready --timeout=10m
kubectl -n mnemosyne logs -l mnemosyne.art/job --follow
```

```text
{"rehearsal": 1, "of": 150, "phase": "Carrying"}
{"rehearsal": 2, "of": 150, "phase": "Carrying"}
```

`Carrying` means that the backup is not complete yet, and `Verified` that it is.
Open the gallery, which is made anew every five minutes:

```bash
kubectl -n mnemosyne port-forward service/atelier-atelier-gallery 8080:80
```

It is at <http://localhost:8080>. The pages load typefaces from Google Fonts and
the player from jsDelivr, so your browser needs the Internet.

### Use a model

The model has to accept pictures, because composers look at their engraved scores,
and to answer with JSON by a schema. There are two kinds of API: that of
Anthropic, and the one of OpenAI, which most servers for local models offer as
well. A server that knows JSON but no schemas needs `structured: json_object`, and
one that knows neither `structured: prompt`.

First put the API key into a Secret in the namespace of the atelier. The command
reads it from the keyboard, so it stays out of the history of your shell:

```bash
read -rs API_KEY
kubectl -n mnemosyne create secret generic model-api --from-file=api-key=<(printf %s "$API_KEY")
```

In Cozystack, the order names the model and that Secret:

```yaml
spec:
  model:
    api: anthropic            # or openai
    baseURL: https://api.anthropic.com/v1
    name: <name of the model>
    keySecret: model-api
    priceIn: 0                # dollars per million tokens, from your provider's price list
    priceOut: 0
    budget: 0                 # dollars per month, needs both prices
```

With Helm, put this into `atelier.yaml` in place of `window` and
`rehearsalNights`, and run `helm upgrade` with the same arguments as
`helm install`:

```yaml
addon:
  mode: API                   # background for a model inside the cluster
  window: {kind: continuous}
  budget: 0
  env:
    - name: MODEL_API_KEY
      valueFrom: {secretKeyRef: {name: model-api, key: api-key}}
models:
  endpoints:
    model:
      backend: anthropic      # or openai
      location: external      # cluster for a model inside the cluster
      base_url: https://api.anthropic.com/v1
      model: <name of the model>
      key_env: MODEL_API_KEY
      vision: true
      timeout: 900
      max_tokens: 16000
      price_in: 0
      price_out: 0
  roles: {artist: [model], critic: [model], chronicler: [model], eye: [model]}
```

An atelier that began without a model goes on with the same creators.

Orchestral works need instruments that the images do not contain. Order them with
`orchestraSamples: true`, or `addon.samples.download: true` in Helm: the atelier
then downloads more than a gigabyte into its volume when it starts. Without them
those works are scores without a recording. [What the images
contain](marketplace/images/THIRD_PARTY.md) tells why.

### What a model costs

The creators work in real time and rest between ten minutes and several hours
after each work. An atelier begins with one creator, and more arrive within weeks.
For one work that succeeds at the first attempt they make

| Creator | Requests | Input |
| --- | --- | --- |
| Composer | 9 | 109,000 characters, about 27,000 tokens, and two pictures of score pages |
| Writer | 9 | 39,000 characters, about 10,000 tokens |

This was counted with a stand-in for a model that is content with everything, so
it is the least a work can take. A real model rejects sketches and drafts and is
asked again. During development, a composer's work with a sketch and three drafts
cost about 7 dollars with a large model. Reviews, chronicles and translations come
on top.

With both prices set, the atelier counts what it spends in `spend.jsonl` in its
volume, and `budget` stops all its requests for the rest of the month once the sum
is reached. Requests under way are finished, so set the limit of your provider as
well.

### Restore a cluster

Fetch the works. The gallery offers all of them as one archive, and `mnemo works
export` copies them out of the volume. Do this now and then while the cluster
lives, because a backup inside a lost cluster is lost with it:

```bash
curl -fsS http://localhost:8080/carriers.tar.gz | tar -xz
```

See what is in them. This contacts no cluster:

```bash
mnemo restore --works ./carriers --key ./mnemosyne-keys/owner.key --output ./recovered --dry-run
```

`recovered/manifests.yaml` has the objects, and `recovered/report.json` tells which
works were read. If the backup is not complete yet, the command says how many
frames it has and how many it needs.

Then prepare the new cluster. Install the operators whose objects are in the
backup. Install the atelier as well, with the same `ownerPublic` and with
`addon.suspend: true`, so that it does not begin a new life. Then apply:

```bash
mnemo restore --works ./carriers --key ./mnemosyne-keys/owner.key --output ./applied \
  --apply --kubeconfig ./new.kubeconfig --context <context of the new cluster>
```

This runs `kubectl`. Objects that the new cluster already has stay as they are.
Secrets and the contents of volumes come from your other backups. [Restore](README.md#restore-into-a-new-cluster)
describes each step and how to return to an earlier moment.

### Install the handbook and the lab

```bash
helm install handbook oci://ghcr.io/tym83/mnemosyne/charts/mnemosyne-handbook --version 0.3.0 \
  --namespace mnemosyne --create-namespace --wait
helm install lab oci://ghcr.io/tym83/mnemosyne/charts/mnemosyne-lab --version 0.3.0 \
  --namespace mnemosyne --wait
kubectl -n mnemosyne port-forward service/lab 8081:80
```

Open <http://localhost:8081/labs/>. The handbook is at `service/handbook`, under
`/handbook/`. With `--set host=lab.example.org` the chart creates an Ingress over
HTTPS, whose certificate comes from cert-manager.

### Remove with Helm

```bash
helm uninstall atelier handbook lab --namespace mnemosyne
```

This stops the atelier. Its volume, its records and its key stay, and an
installation with the same name continues them. To delete everything, fetch the
works first if you want to keep them, and then run the commands below. The first
one takes off a mark that only the running controller would remove, and without
it the namespace would never finish deleting:

```bash
kubectl -n mnemosyne get ateliers -o name | xargs -I{} kubectl -n mnemosyne patch {} \
  --type merge -p '{"metadata":{"finalizers":null}}'
kubectl delete namespace mnemosyne
```

The definitions of the types stay in the cluster. Deleting them deletes the
records of every atelier in it, so do that only after the last one is gone:

```bash
kubectl get crd -o name | grep '\.mnemosyne\.art$' | xargs kubectl delete
```

## On your own computer

[kind](https://kind.sigs.k8s.io/) runs a cluster in Docker. Give Docker 4 GB of
memory:

```bash
kind create cluster --name mnemosyne
```

Then make [your keys](#your-keys) and follow [Install an
atelier](#install-an-atelier). The downloads take about 1 GB. `kind delete cluster
--name mnemosyne` removes everything, including the works.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| `mnemosyne: set cluster to the name of a Kubernetes cluster in this tenant` | The order needs `cluster`, the name under which the cluster was ordered |
| `mnemosyne: a budget needs model.priceIn and model.priceOut` | The atelier can only count dollars when it knows the prices |
| `provide addon.key.ownerPublic` | Put the public key from `mnemo keys new` into `atelier.yaml` |
| The pod waits with `CreateContainerConfigError` | The Secret with the API key is missing in the namespace of the atelier, or its key is not called `api-key` |
| The pod stays `Pending` | `kubectl describe pod` names the reason. The atelier needs 512 MiB of memory, and a volume that the storage class can create. Its pods have the lowest priority and wait until there is room |
| The gallery says that the atelier is composing | It has no works yet. The page looks again by itself. If it stays, look into the log of the pod with the label `mnemosyne.art/job` or `mnemosyne.art/life` |
| `no snapshot is complete yet` | The works do not hold the whole state. Wait for further nights, or set `snapshotNamespace` to make the state smaller |
| `model HTTP 401` or `model HTTP 400` in the log | The API refused the key, or does not know the model or the form of the request. Look at `structured` |
| `budget reached` in the log | The atelier goes on next month, or when you raise `budget` |
| `invalid ownership metadata` in the HelmRelease | An atelier with this name was installed in that cluster by other means. Choose another name |
| The namespace stays `Terminating` | Take the mark off the atelier with the first command of [Remove with Helm](#remove-with-helm) |
| `error: secrets is forbidden` in a tenant | Read `tenantsecret` in place of `secret` |

Questions and bugs: <https://github.com/tym83/mnemosyne/issues>.
