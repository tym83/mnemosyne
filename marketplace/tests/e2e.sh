#!/usr/bin/env bash
# Installs the applications the way a tenant of Cozystack gets them and the way
# INSTALL.md tells everybody else to, and uses them:
#
#   MNEMO=<path to the command> marketplace/tests/e2e.sh <kind cluster> <registry container>
#
# It makes a kind cluster of that name, and a registry beside it that stands in
# for ghcr.io, with the local images ghcr.io/tym83/mnemosyne/{controller,studio,site}:dev.
# The cluster plays two parts: the platform, with Flux, where the order is made,
# and the tenant's Kubernetes cluster, which the order reaches through a
# kubeconfig Secret. The charts come from a small server in the cluster, as
# ExternalArtifacts, because nothing is published yet. Needs flux 2.7 or later.
set -euo pipefail

kind=${1:?name the kind cluster}
registry=${2:?name the registry container}
mnemo=${MNEMO:-mnemo}
market=$(cd "$(dirname "$0")/.." && pwd)
ns=tenant-e2e
name=mnemosyne-demo
nights=${NIGHTS:-30}
work=$(mktemp -d)
export KUBECONFIG="$work/platform"
forward=
finish() {
  [ -z "$forward" ] || kill "$forward" 2>/dev/null || true
  rm -rf "$work"
}
trap finish EXIT
die() {
  echo "FAIL $*" >&2
  kubectl get pods -A >&2 || true
  kubectl -n "$name" logs -l mnemosyne.art/job --tail=30 >&2 || true
  exit 1
}
ok() { echo "ok   $*"; }
k() { kubectl -n "$ns" "$@"; }
in_tenant() { kubectl -n "$name" "$@"; }

# until_ok <seconds> <command...>: repeats it until it succeeds.
until_ok() {
  local left=$1
  shift
  until "$@" >"$work/last" 2>&1; do
    left=$((left - 2))
    [ "$left" -gt 0 ] || { cat "$work/last" >&2; return 1; }
    sleep 2
  done
}

# forward_to <namespace> <service>: sets $url.
forward_to() {
  [ -z "$forward" ] || kill "$forward" 2>/dev/null || true
  : >"$work/forward"
  kubectl -n "$1" port-forward "service/$2" :80 >"$work/forward" 2>&1 &
  forward=$!
  until_ok 30 grep -q '^Forwarding from 127' "$work/forward"
  url=http://127.0.0.1:$(sed -n 's/^Forwarding from 127.0.0.1:\([0-9]*\).*/\1/p' "$work/forward")
}

kind create cluster --name "$kind" --wait 3m >/dev/null 2>&1
docker run -d --name "$registry" --network kind -p 127.0.0.1::5000 registry:2 >/dev/null
port=$(docker port "$registry" 5000/tcp | sed 's/.*://')
docker exec "$kind-control-plane" mkdir -p /etc/containerd/certs.d/ghcr.io
docker exec -i "$kind-control-plane" sh -c 'cat >/etc/containerd/certs.d/ghcr.io/hosts.toml' <<TOML
server = "https://ghcr.io"
[host."http://$registry:5000"]
  capabilities = ["pull", "resolve"]
TOML
for image in controller studio site; do
  local_ref="127.0.0.1:$port/tym83/mnemosyne/$image:dev"
  docker tag "ghcr.io/tym83/mnemosyne/$image:dev" "$local_ref"
  docker push -q "$local_ref" >/dev/null
  echo "$image $(docker inspect -f '{{range .RepoDigests}}{{println .}}{{end}}' "$local_ref" | sed -n "s#^127.0.0.1:$port/.*@##p" | head -1)" >>"$work/digests"
  docker rmi "$local_ref" >/dev/null
done
"$market/tools/stage.sh" "$work/staged" dev "$work/digests" >/dev/null
packages=$work/staged/mnemosyne/packages
ok "the images are in a registry, and the charts name them by digest"

"$mnemo" keys new --output "$work/keys" >"$work/keys.json"
owner=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["ownerPublic"])' "$work/keys.json")
[[ $owner =~ ^[0-9a-f]{64}$ ]] || die "mnemo printed no public key"

# --- the platform -------------------------------------------------------------
flux install --components=source-controller,helm-controller >/dev/null 2>&1
kubectl -n flux-system patch deployment helm-controller --type=json \
  -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--feature-gates=ExternalArtifact=true"}]' >/dev/null
kubectl -n flux-system rollout status deployment/helm-controller --timeout=3m >/dev/null
kubectl create namespace "$ns" >/dev/null
kubectl label namespace "$ns" pod-security.kubernetes.io/enforce=restricted >/dev/null
# The kubeconfig that a Kubernetes application of Cozystack leaves in the tenant.
kind get kubeconfig --name "$kind" | sed 's#server: .*#server: https://kubernetes.default.svc#' >"$work/kubeconfig"
k create secret generic kubernetes-apps-admin-kubeconfig --from-file=super-admin.svc="$work/kubeconfig" >/dev/null

helm package "$packages/system/mnemosyne-cluster" -d "$work/tgz" >/dev/null
mv "$work"/tgz/*.tgz "$work/tgz/mnemosyne.tgz"
k create configmap artifacts --from-file="$work/tgz/mnemosyne.tgz" >/dev/null
k apply -f - >/dev/null <<YAML
apiVersion: v1
kind: Pod
metadata: {name: artifacts, labels: {app: artifacts}}
spec:
  securityContext: {runAsNonRoot: true, runAsUser: 101, seccompProfile: {type: RuntimeDefault}}
  containers:
    - name: web
      image: $(cat "$packages/apps/mnemosyne-lab/images/site.tag")
      securityContext: {allowPrivilegeEscalation: false, capabilities: {drop: [ALL]}}
      volumeMounts: [{name: files, mountPath: /usr/share/nginx/html, readOnly: true}]
  volumes: [{name: files, configMap: {name: artifacts}}]
---
apiVersion: v1
kind: Service
metadata: {name: artifacts}
spec: {selector: {app: artifacts}, ports: [{port: 80, targetPort: 8080}]}
---
apiVersion: source.toolkit.fluxcd.io/v1
kind: ExternalArtifact
metadata: {name: mnemosyne-apps-default-mnemosyne-cluster}
spec: {}
YAML
k wait pod/artifacts --for=condition=Ready --timeout=3m >/dev/null
digest=sha256:$(sha256sum "$work/tgz/mnemosyne.tgz" | cut -d' ' -f1)
now=$(date -u +%FT%TZ)
k patch externalartifact mnemosyne-apps-default-mnemosyne-cluster --subresource=status --type=merge -p "{\"status\": {
  \"artifact\": {\"url\": \"http://artifacts.$ns.svc/mnemosyne.tgz\", \"path\": \"mnemosyne.tgz\", \"revision\": \"e2e@$digest\",
    \"digest\": \"$digest\", \"size\": $(wc -c <"$work/tgz/mnemosyne.tgz"), \"lastUpdateTime\": \"$now\"},
  \"conditions\": [{\"type\": \"Ready\", \"status\": \"True\", \"reason\": \"Test\", \"message\": \"e2e\", \"lastTransitionTime\": \"$now\"}]}}" >/dev/null

# --- an order without a model --------------------------------------------------
kubectl create namespace e2e-shop >/dev/null
kubectl -n e2e-shop create configmap menu --from-literal=soup=borscht >/dev/null
kubectl -n e2e-shop create secret generic till --from-literal=pin=e2e-pin-300 >/dev/null
order() {
  helm upgrade --install "$name" "$packages/apps/mnemosyne" -n "$ns" \
    --set "cluster=apps,ownerPublicKey=$owner,artifactNamespace=$ns,snapshotNamespace=e2e-shop,rehearsalNights=$nights,size=2Gi" "$@" >/dev/null
  k wait "helmrelease/$name-cluster" --for=condition=Ready --timeout=5m >/dev/null || die "$(k get helmrelease -o yaml)"
}
order --set sound=false
ok "an order puts an atelier into the tenant's cluster"
key() { in_tenant get secret "$name-atelier-key" -o jsonpath='{.data.atelier\.key}'; }
first_key=$(key)
[ "$(base64 -d <<<"$first_key" | wc -c)" = 32 ] || die "the atelier has no key of its own"
! kubectl get secrets -A -o json | grep -q "$(base64 -w0 <"$work/keys/owner.key")" || die "the owner's key is in the cluster"
ok "the atelier has a key of its own, and the owner's private key is nowhere"

phase() { in_tenant get ateliers "$name-atelier" -o jsonpath='{.status.phase}'; }
lived() { [ "$(phase)" = JobSucceeded ]; }
until_ok 600 lived || die "the rehearsal did not end: $(phase)"
in_tenant logs -l mnemosyne.art/job --tail=-1 | grep -q "\"rehearsal\": $nights, " || die "it lived fewer than $nights nights"
ok "it lived $nights nights in a row and one more"
works=$(in_tenant get opera -o name | wc -l)
[ "$works" -gt 0 ] || die "there are no works"

in_tenant rollout status "deployment/$name-atelier-gallery" --timeout=3m >/dev/null
forward_to "$name" "$name-atelier-gallery"
shown() { curl -fsS "$url/" | grep -q "The first $nights nights of this atelier were a rehearsal"; }
until_ok 420 shown || die "the gallery does not show the works"
curl -fsS "$url/carriers.tar.gz" | tar -xz -C "$work"
ok "the gallery shows $works works and says that they were a rehearsal"

"$mnemo" restore --works "$work/carriers" --key "$work/keys/owner.key" --output "$work/recovered" --dry-run >/dev/null
grep -q borscht "$work/recovered/manifests.yaml" || die "the menu is not in the backup"
! grep -rq "e2e-pin-300\|$(printf e2e-pin-300 | base64)" "$work/recovered" || die "the backup has the value of a Secret"
ok "the owner's key opens the backup, and no Secret is in it"
base64 -d <<<"$first_key" >"$work/atelier.key"
! "$mnemo" restore --works "$work/carriers" --key "$work/atelier.key" --output "$work/stolen" --dry-run >/dev/null 2>&1 || die "the atelier's key opens the backup"
ok "the atelier's key does not"
kubectl -n e2e-shop delete configmap menu >/dev/null
"$mnemo" restore --works "$work/carriers" --key "$work/keys/owner.key" --output "$work/applied" --apply \
  --kubeconfig "$KUBECONFIG" --context "kind-$kind" >/dev/null
[ "$(kubectl -n e2e-shop get configmap menu -o jsonpath='{.data.soup}')" = borscht ] || die "the menu did not come back"
ok "and a deleted object comes back from the works"

# --- the same atelier with a model ----------------------------------------------
kubectl create namespace e2e-model >/dev/null
kubectl -n e2e-model create configmap model --from-file="$market/tests/model.py" \
  --from-file=tintinnabuli.json="$market/../src/mnemosyne/music/schools/plans/tintinnabuli.json" >/dev/null
kubectl -n e2e-model apply -f - >/dev/null <<YAML
apiVersion: v1
kind: Pod
metadata: {name: model, labels: {app: model}}
spec:
  containers:
    - name: model
      image: python:3.12-slim-bookworm
      command: [python, /model/model.py, "8080", /model]
      env: [{name: API_KEY, value: e2e-model-key}]
      readinessProbe: {httpGet: {path: /calls, port: 8080}}
      volumeMounts: [{name: files, mountPath: /model}]
  volumes: [{name: files, configMap: {name: model}}]
---
apiVersion: v1
kind: Service
metadata: {name: model}
spec: {selector: {app: model}, ports: [{port: 80, targetPort: 8080}]}
YAML
kubectl -n e2e-model wait pod/model --for=condition=Ready --timeout=3m >/dev/null
order --set model.api=openai,model.baseURL=http://model.e2e-model.svc/v1,model.name=stand-in,model.keySecret=model-api
life() { in_tenant get pods -l mnemosyne.art/life -o jsonpath='{.items[*].status.containerStatuses[*].state.waiting.reason}'; }
waits() { [ "$(life)" = CreateContainerConfigError ]; }
until_ok 180 waits || die "the atelier does not wait for the Secret: $(life)"
in_tenant create secret generic model-api --from-literal=api-key=e2e-model-key >/dev/null
in_tenant wait pod -l mnemosyne.art/life --for=condition=Ready --timeout=10m >/dev/null
[ "$(key)" = "$first_key" ] || die "an upgrade changed the atelier's key"
ok "with a model it waits for the Secret with the API key, and keeps its own key"
in_tenant exec deploy/"$name-atelier-gallery" -- python -c "
import json, pathlib
life = json.loads(pathlib.Path('/works/$name-atelier/lineage.json').read_text())
assert life['night'] > $nights, life['night']" || die "the atelier began a new life"
ok "and goes on with the creators it had"
in_tenant exec deploy/"$name-atelier-gallery" -- python -c "import mnemosyne.operator.life" >/dev/null
asked() {
  kubectl -n e2e-model exec model -- python -c "
import json, urllib.request
calls = json.load(urllib.request.urlopen('http://127.0.0.1:8080/calls'))
assert calls and all(c['key'] for c in calls), calls[:3]"
}
until_ok 1200 asked || die "the model was not asked with the key from the Secret"
ok "the model is asked with the key from the Secret"
! in_tenant logs -l mnemosyne.art/life --tail=-1 | grep -q e2e-model-key || die "the API key is in the log"

# --- removal ----------------------------------------------------------------------
helm uninstall "$name" -n "$ns" >/dev/null
k wait "helmrelease/$name-cluster" --for=delete --timeout=3m >/dev/null
gone() { [ -z "$(in_tenant get pods -o name)" ]; }
until_ok 180 gone || die "something still runs: $(in_tenant get pods)"
in_tenant get "persistentvolumeclaim/$name-works" "ateliers/$name-atelier" "secret/$name-atelier-key" >/dev/null || die "the works are gone"
ok "deleting the order stops everything, also what asks the model, and keeps the works and the key"
order --set suspend=true
[ "$(key)" = "$first_key" ] || die "a new order did not find the old key"
ok "a new order with the same name takes them up again"
helm uninstall "$name" -n "$ns" >/dev/null
k wait "helmrelease/$name-cluster" --for=delete --timeout=3m >/dev/null

# --- any Kubernetes, as in INSTALL.md ------------------------------------------------
sed -n '/^addon:$/,/^```$/p' "$market/../INSTALL.md" | sed '/^```$/,$d' |
  sed "s/<ownerPublic, printed by mnemo keys new>/$owner/; s/rehearsalNights: .*/rehearsalNights: 2/" >"$work/atelier.yaml"
helm install atelier "$packages/system/mnemosyne-cluster" -n mnemosyne --create-namespace --values "$work/atelier.yaml" >/dev/null
alone() { [ "$(kubectl -n mnemosyne get ateliers atelier-atelier -o jsonpath='{.status.phase}')" = JobSucceeded ]; }
until_ok 900 alone || { kubectl -n mnemosyne logs -l mnemosyne.art/job --tail=30 >&2; die "the atelier of INSTALL.md did not live its nights"; }
ok "the values of INSTALL.md make an atelier with helm alone, with sound"

for app in handbook lab; do
  helm install "$app" "$packages/apps/mnemosyne-$app" -n "$ns" --wait --timeout 3m >/dev/null
  forward_to "$ns" "$app"
  curl -fsSL "$url/" | grep -q '<main' || die "$app has no first page"
done
curl -fsSI "$url/labs/pyodide/pyodide.mjs" | grep -qi '^content-type: application/javascript' || die "the browser would refuse pyodide.mjs"
curl -fsS "$url/handbook/install.html" | grep -q 'Your keys' || die "the handbook has no installation page"
ok "the handbook and the lab are served"

kubectl -n mnemosyne get pods -l mnemosyne.art/job -o name | grep -q . || die "the label that INSTALL.md follows is not on the pod"
helm uninstall atelier -n mnemosyne >/dev/null
stopped() { [ -z "$(kubectl -n mnemosyne get pods -o name)" ]; }
until_ok 180 stopped || die "helm uninstall left pods: $(kubectl -n mnemosyne get pods)"
kubectl -n mnemosyne get persistentvolumeclaims,ateliers,secrets -o name | grep -q atelier || die "helm uninstall took the works along"
# The commands of "To delete everything".
# The types go last: they take every atelier with them, and wait for each.
for space in mnemosyne "$name"; do
  kubectl -n "$space" get ateliers -o name | xargs -I{} kubectl -n "$space" patch {} \
    --type merge -p '{"metadata":{"finalizers":null}}' >/dev/null
  timeout 180 kubectl delete namespace "$space" >/dev/null || die "the namespace stays: $(kubectl get namespace "$space" -o yaml)"
done
kubectl get crd -o name | grep '\.mnemosyne\.art$' | xargs timeout 180 kubectl delete >/dev/null || die "the types stay"
ok "removing works as INSTALL.md says"
[ -z "${LAB_TESTS:-}" ] || SITE="$url" "$LAB_TESTS"
ok "all"
