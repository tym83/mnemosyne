# Установка Mnemosyne

[English version](INSTALL.md)

Mnemosyne — это мастерская, которая живёт в кластере Kubernetes. Она сочиняет музыку, пишет прозу и прячет в своих работах зашифрованную резервную копию кластера. Работы показывает галерея. Если кластер погибнет, программа `mnemo` восстановит его объекты по уцелевшим работам.

## Что вы получите

| Приложение | Что оно делает | Cozystack | Любой Kubernetes | Свой компьютер |
| --- | --- | --- | --- | --- |
| Mnemosyne | Мастерская с галереей и резервной копией в работах | да, в кластере Kubernetes, который там заказан | да, с Helm | да, в kind |
| Mnemosyne Handbook | Документация в виде сайта, на английском языке | да | да, с Helm | да, в kind |
| Mnemosyne Lab | Четыре упражнения с резервной копией в браузере, на английском языке | да | да, с Helm | да, в kind |
| `mnemo` | Создаёт ключи и восстанавливает кластер по работам | нет, это программа | нет, это программа | да |

Образы собраны для amd64 и arm64.

### С языковой моделью и без неё

Модель мастерской не обязательна. Без неё 28 композиторских школ пишут музыку по правилам, резервная копия получается полной, её можно восстановить, а к внешним сервисам мастерская не обращается. Писателям модель нужна: без неё они рождаются и живут, но текстов не оставляют. Вместо названий у работ номера.

С вашей собственной моделью творцы выбирают замыслы, делают эскизы, сомневаются и начинают заново, писатели пишут, критики рецензируют, а летописец рассказывает об их жизни. Вы указываете адрес API и секрет с ключом и сами платите провайдеру. Чего ожидать, описано в разделе [Сколько стоит модель](#сколько-стоит-модель). Резервная копия модели никогда не передаётся.

### Когда резервная копия станет полной

Состояние кластера распределено по многим работам, и восстановить его можно, когда их накопится достаточно. У мастерской без модели одна ночь в сутки, поэтому новая сначала репетирует: проживает подряд 150 ночей, что занимает несколько минут. Какие это были ночи, сказано в галерее. Для 240 объектов нового кластера 150 ночей хватает, а для вдвое большего состояния понадобится вдвое больше. Уменьшить состояние можно двумя способами: параметр `snapshotNamespace` ограничивает копию одним неймспейсом, а определения типов, которые добавляют операторы, попадают в неё, только если вы об этом попросите.

В резервную копию входят объекты API Kubernetes, перечисленные в [описи](README.ru.md#что-попадает-в-бэкап). Секретов в ней нет, если вы не включили их сами, и содержимого томов нет никогда.

## Ваши ключи

Всё начинается на вашем компьютере. Программе `mnemo` нужен Python; если его нет, его скачает [uv](https://docs.astral.sh/uv/getting-started/installation/):

```bash
uv tool install --python 3.12 git+https://github.com/tym83/mnemosyne@v0.3.0
mnemo keys new --output ./mnemosyne-keys
```

Вторая команда печатает строку JSON. Значение `ownerPublic` в ней, 64 шестнадцатеричные цифры, — ваш открытый ключ, он понадобится мастерской.

**Резервную копию открывает только файл `mnemosyne-keys/owner.key`. Храните его копию вне своего компьютера и никогда не помещайте его в кластер.** Если этот ключ потерян, восстановить резервную копию не сможет никто: ни мастерская, ни авторы Mnemosyne. В таком случае установите новую мастерскую с новым открытым ключом, пока кластер ещё работает.

`mnemosyne-keys/atelier.key` — ключ для кластера. Здесь он не нужен: чарт создаёт такой ключ сам, в секрете `<release>-atelier-key`. Его открытая половина указана в работах, поэтому его потеря резервной копии не повредит.

## В Cozystack

[Cozystack](https://cozystack.io) — платформа для построения облаков. Администратор подключает к ней каталоги приложений, а тенанты заказывают приложения оттуда.

### Что понадобится

- Cozystack 1.7.1 или новее: более ранние версии не умеют подключать каталог таким способом.
- Чтобы подключить каталог, нужен kubeconfig администратора платформы. Чтобы заказывать из него, нужен kubeconfig тенанта или роль `super-admin` в нём. Роли `admin` доступны только приложения из состава Cozystack.
- Для Mnemosyne нужен кластер Kubernetes, заказанный в том же тенанте. На его нодах должны быть свободны 1 CPU и 2 ГиБ памяти, а в кластере должен быть класс хранения по умолчанию. Мастерская устанавливается в этот кластер и сохраняет его состояние. Справочник и упражнения работают в самом тенанте, им нужно по 16 МиБ.

### Где взять cozypkg и flux

Нужны `cozypkg`, программа для работы с пакетами Cozystack, и `flux`, с помощью которой `cozypkg` скачивает каталог. Возьмите `cozypkg` из последнего релиза Cozystack, даже если ваша платформа старее. Эти команды устанавливают обе программы в `~/.local/bin`.

Linux (для компьютера с процессором ARM укажите `ARCH=arm64`):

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

macOS (для Mac с процессором Intel укажите `ARCH=amd64`):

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

Каждая проверка должна напечатать `OK`. После этого `cozypkg --version` выводит `cozypkg version v1.8.1`, а `flux --version` — `flux version 2.10.2`.

### Подключить каталог (администратору)

Это делается один раз для всей платформы, с kubeconfig её администратора:

```bash
cozypkg tap oci://ghcr.io/tym83/mnemosyne/catalog:v0.3.0
```

Теперь платформа знает о каталоге, но тенанты его ещё не видят. Приложения становятся им доступны, когда создан `Package`:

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

После этого API-сервер Cozystack перезапускается, чтобы узнать о новых видах объектов. Это занимает до трёх минут. Дождитесь, пока новые виды появятся в списке и перезапуск закончится:

```bash
until kubectl api-resources --api-group=apps.cozystack.io 2>/dev/null | grep mnemosyne; do sleep 5; done
kubectl -n cozy-system rollout status deployment/cozystack-api
```

**Не отвечайте на вопросы `cozypkg add` нажатием Enter.** Команда `tap` в конце предлагает выполнить `cozypkg add mnemosyne.apps`, которая создаёт такой же `Package`. В версии 1.8.1 она может сначала спросить о варианте пакетов платформы, которые каталогу не нужны, например `cozystack.keycloak`, и по нажатию Enter установит их. Если вы увидели такой вопрос, нажмите Ctrl-C: пока вы не ответили на последний, ничего не создаётся. Затем воспользуйтесь манифестом.

Команда `tap` проверяет подпись, только если указать, чьей она должна быть, флагами `--certificate-identity` и `--certificate-oidc-issuer`. Каталог подписывает workflow, который его собрал, и до подключения подпись можно проверить программой [cosign](https://docs.sigstore.dev/cosign/system_config/installation/):

```bash
cosign verify ghcr.io/tym83/mnemosyne/catalog:v0.3.0 \
  --certificate-identity https://github.com/tym83/mnemosyne/.github/workflows/publish.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

### Заказать мастерскую (тенанту)

Откройте в панели каталог своего тенанта и выберите Mnemosyne в разделе Art and Culture. То же самое манифестом, для тенанта `example`, в котором есть кластер Kubernetes с именем `apps`:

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

Всё, что относится к этой мастерской, находится в неймспейсе `mnemosyne-demo` кластера `apps`. Чтобы посмотреть на неё, возьмите kubeconfig этого кластера:

```bash
kubectl -n tenant-example get tenantsecret kubernetes-apps-admin-kubeconfig \
  -o go-template='{{index .data "super-admin.conf" | base64decode}}' > apps.kubeconfig
export KUBECONFIG=$PWD/apps.kubeconfig
kubectl -n mnemosyne-demo get ateliers,pods
```

В этом кластере вы администратор, поэтому разделы [Посмотреть на работы](#посмотреть-на-работы), [Подключить модель](#подключить-модель) и [Восстановить кластер](#восстановить-кластер) подходят для него без изменений. Имя релиза и неймспейс в нём — `mnemosyne-demo`.

Остальные поля заказа:

| Поле | Что оно делает |
| --- | --- |
| `snapshotNamespace` | Сохраняет один неймспейс, а не весь кластер |
| `customResourceDefinitions` | Сохраняет и определения типов, которые добавляют операторы |
| `size`, `storageClass` | Том с работами, по умолчанию 20 ГиБ |
| `sound` | Записывает готовую музыку в MP3, по умолчанию включено. Без записи остаются партитуры, и галерея всё равно проигрывает их в браузере |
| `rehearsalNights` | Сколько ночей без модели прожить подряд в начале, по умолчанию 150 |
| `suspend` | Останавливает работу творцов, галерея остаётся |
| `model` | Ваша языковая модель, см. [Подключить модель](#подключить-модель) |
| `gallery.host`, `gallery.ingressClass`, `gallery.clusterIssuer` | Ingress для галереи в заказанном кластере; для него там нужен ingress-контроллер |

### Заказать справочник и упражнения (тенанту)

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

Дайте сайту собственное имя, которое указывает на ingress вашего тенанта. Какие имена на него указывают, знает администратор:

```bash
kubectl -n tenant-example patch mnemosynelabs demo --type merge -p '{"spec":{"host":"lab.example.org"}}'
```

После этого сайт открывается по адресу `https://lab.example.org`. Без имени посмотреть его может только администратор платформы, потому что ролям тенанта перенаправлять порты не разрешено:

```bash
kubectl -n tenant-example port-forward service/mnemosyne-lab-demo 8080:80
```

Упражнения открываются по адресу <http://localhost:8080/labs/>. Service справочника называется `mnemosyne-handbook-demo`.

### Удалить из Cozystack

Сначала тенанты удаляют свои заказы:

```bash
kubectl -n tenant-example delete mnemosynes demo
kubectl -n tenant-example delete mnemosynehandbooks demo
kubectl -n tenant-example delete mnemosynelabs demo
```

Работы остаются в заказанном кластере: том, записи и ключ мастерской сохраняются, и заказ с тем же именем продолжит её жизнь. Чтобы удалить и их, выполните в этом кластере команды из раздела [Удалить с помощью Helm](#удалить-с-помощью-helm) с неймспейсом `mnemosyne-demo`.

Затем администратор удаляет пакет и отключает каталог. Команда `cozypkg del` попросит подтверждения:

```bash
cozypkg del mnemosyne.apps
cozypkg untap mnemosyne.apps
```

## В любом Kubernetes

Понадобятся `kubectl`, [Helm](https://helm.sh/docs/intro/install/) 3.8 или новее и кластер версии 1.29 или новее с классом хранения по умолчанию. Cozystack и Flux не нужны.

### Установить мастерскую

Запишите свой открытый ключ в `atelier.yaml`:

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

Чарт читает объекты всего кластера, кроме секретов, поэтому для установки нужны права администратора кластера. Все его параметры описаны в [README чарта](charts/mnemosyne/README.md) (на английском языке).

### Посмотреть на работы

Первый под репетирует. Следите за ним, подставив свои имена вместо `mnemosyne` и `atelier`:

```bash
kubectl -n mnemosyne wait pod -l mnemosyne.art/job --for=condition=Ready --timeout=10m
kubectl -n mnemosyne logs -l mnemosyne.art/job --follow
```

```text
{"rehearsal": 1, "of": 150, "phase": "Carrying"}
{"rehearsal": 2, "of": 150, "phase": "Carrying"}
```

`Carrying` означает, что резервная копия ещё не полная, `Verified` — что она готова. Откройте галерею, она обновляется раз в пять минут:

```bash
kubectl -n mnemosyne port-forward service/atelier-atelier-gallery 8080:80
```

Она открывается по адресу <http://localhost:8080>. Шрифты страницы загружают с Google Fonts, а проигрыватель — с jsDelivr, поэтому браузеру нужен интернет.

### Подключить модель

Модель должна принимать изображения, потому что композиторы смотрят на свои свёрстанные партитуры, и отвечать в формате JSON по заданной схеме. Поддерживаются два вида API: Anthropic и OpenAI; второй предлагает и большинство серверов для локальных моделей. Если сервер умеет отвечать в JSON, но не знает схем, укажите `structured: json_object`, а если не умеет ни того ни другого — `structured: prompt`.

Сначала сохраните ключ API в секрет в неймспейсе мастерской. Команда читает ключ с клавиатуры, поэтому в историю командной строки он не попадёт:

```bash
read -rs API_KEY
kubectl -n mnemosyne create secret generic model-api --from-file=api-key=<(printf %s "$API_KEY")
```

В Cozystack модель и этот секрет указываются в заказе:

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

С Helm впишите это в `atelier.yaml` вместо `window` и `rehearsalNights` и выполните `helm upgrade` с теми же аргументами, что и `helm install`:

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

Если мастерская начинала без модели, её творцы остаются прежними.

Для оркестровых работ нужны инструменты, которых в образах нет. Включите их параметром `orchestraSamples: true`, а в Helm — `addon.samples.download: true`. Тогда при запуске мастерская скачает на свой том больше гигабайта. Без этих инструментов такие работы остаются партитурами без записи. Почему их нет в образах, сказано в [списке их содержимого](marketplace/images/THIRD_PARTY.md) (на английском языке).

### Сколько стоит модель

Творцы работают в реальном времени и после каждой работы отдыхают от десяти минут до нескольких часов. Сначала в мастерской один творец, остальные появляются в течение нескольких недель. На работу, которая удалась с первой попытки, уходит:

| Творец | Запросы | Что отправляется модели |
| --- | --- | --- |
| Композитор | 9 | 109 000 символов, около 27 000 токенов, и два изображения страниц партитуры |
| Писатель | 9 | 39 000 символов, около 10 000 токенов |

Эти числа получены с заменителем модели, который всем доволен, поэтому меньше потратить нельзя. Настоящая модель отвергает эскизы и черновики, и её спрашивают снова. Во время разработки работа композитора с эскизом и тремя черновиками обходилась с большой моделью примерно в 7 долларов. К этому добавляются рецензии, хроника и переводы.

Если указаны обе цены, мастерская записывает расходы в файл `spend.jsonl` на своём томе, а параметр `budget` останавливает все обращения к модели до конца месяца, когда сумма достигнута. Уже начатые запросы при этом завершаются, поэтому установите ограничение и у провайдера.

### Восстановить кластер

Скачайте работы. Галерея отдаёт их все одним архивом, а команда `mnemo works export` копирует их с тома. Делайте это время от времени, пока кластер работает: резервная копия, которая осталась внутри потерянного кластера, теряется вместе с ним.

```bash
curl -fsS http://localhost:8080/carriers.tar.gz | tar -xz
```

Посмотрите, что в них есть. К кластерам эта команда не обращается:

```bash
mnemo restore --works ./carriers --key ./mnemosyne-keys/owner.key --output ./recovered --dry-run
```

Объекты записаны в `recovered/manifests.yaml`, а какие работы удалось прочитать, сказано в `recovered/report.json`. Если резервная копия ещё не полная, команда сообщит, сколько фрагментов есть и сколько нужно.

Затем подготовьте новый кластер. Установите операторы, объекты которых есть в резервной копии. Установите и мастерскую, с тем же `ownerPublic` и с `addon.suspend: true`, чтобы она не начала новую жизнь. После этого примените объекты:

```bash
mnemo restore --works ./carriers --key ./mnemosyne-keys/owner.key --output ./applied \
  --apply --kubeconfig ./new.kubeconfig --context <context of the new cluster>
```

Команда запускает `kubectl`. Объекты, которые в новом кластере уже есть, не меняются. Секреты и содержимое томов восстановите из других резервных копий. Каждый шаг и способ вернуться к более раннему моменту описаны в разделе [Восстановление в новый кластер](README.ru.md#восстановление-в-новый-кластер).

### Установить справочник и упражнения

```bash
helm install handbook oci://ghcr.io/tym83/mnemosyne/charts/mnemosyne-handbook --version 0.3.0 \
  --namespace mnemosyne --create-namespace --wait
helm install lab oci://ghcr.io/tym83/mnemosyne/charts/mnemosyne-lab --version 0.3.0 \
  --namespace mnemosyne --wait
kubectl -n mnemosyne port-forward service/lab 8081:80
```

Откройте <http://localhost:8081/labs/>. Справочник доступен через `service/handbook` по пути `/handbook/`. С параметром `--set host=lab.example.org` чарт создаёт Ingress с HTTPS, сертификат для него выпускает cert-manager.

### Удалить с помощью Helm

```bash
helm uninstall atelier handbook lab --namespace mnemosyne
```

Эта команда останавливает мастерскую. Том, записи и ключ остаются, и установка с тем же именем продолжит её жизнь. Чтобы удалить всё, сначала скачайте работы, если хотите их сохранить, а затем выполните команды ниже. Первая снимает отметку, которую обычно снимает только работающий контроллер: без этого удаление неймспейса никогда не закончится.

```bash
kubectl -n mnemosyne get ateliers -o name | xargs -I{} kubectl -n mnemosyne patch {} \
  --type merge -p '{"metadata":{"finalizers":null}}'
kubectl delete namespace mnemosyne
```

Определения типов остаются в кластере. Вместе с ними удаляются записи всех мастерских, поэтому делайте это, только когда ни одной мастерской больше нет:

```bash
kubectl get crd -o name | grep '\.mnemosyne\.art$' | xargs kubectl delete
```

## На своём компьютере

[kind](https://kind.sigs.k8s.io/) запускает кластер в Docker. Выделите Docker 4 ГБ памяти:

```bash
kind create cluster --name mnemosyne
```

Затем создайте [свои ключи](#ваши-ключи) и выполните раздел [Установить мастерскую](#установить-мастерскую). Скачать придётся около 1 ГБ. Команда `kind delete cluster --name mnemosyne` удаляет всё, в том числе работы.

## Если что-то не работает

| Что вы видите | Что делать |
| --- | --- |
| `mnemosyne: set cluster to the name of a Kubernetes cluster in this tenant` | В заказе нужно указать `cluster` — имя, под которым заказан кластер |
| `mnemosyne: a budget needs model.priceIn and model.priceOut` | Чтобы считать расходы в долларах, мастерской нужны цены |
| `provide addon.key.ownerPublic` | Запишите в `atelier.yaml` открытый ключ, который напечатала команда `mnemo keys new` |
| Под ждёт с причиной `CreateContainerConfigError` | В неймспейсе мастерской нет секрета с ключом API, или ключ в нём называется не `api-key` |
| Под остаётся в состоянии `Pending` | Причину называет `kubectl describe pod`. Мастерской нужны 512 МиБ памяти и том, который может создать класс хранения. У её подов самый низкий приоритет, и они ждут, пока освободится место |
| Галерея сообщает, что мастерская сочиняет | Работ ещё нет, страница обновится сама. Если это не проходит, посмотрите журнал пода с меткой `mnemosyne.art/job` или `mnemosyne.art/life` |
| `no snapshot is complete yet` | В работах ещё нет всего состояния. Подождите следующих ночей или уменьшите состояние параметром `snapshotNamespace` |
| `model HTTP 401` или `model HTTP 400` в журнале | API отклонил ключ либо не знает такой модели или формы запроса. Проверьте `structured` |
| `budget reached` в журнале | Мастерская продолжит в следующем месяце или когда вы увеличите `budget` |
| `invalid ownership metadata` в HelmRelease | Мастерская с этим именем уже установлена в кластер другим способом. Выберите другое имя |
| Неймспейс остаётся в состоянии `Terminating` | Снимите отметку с мастерской первой командой из раздела [Удалить с помощью Helm](#удалить-с-помощью-helm) |
| `error: secrets is forbidden` в тенанте | Читайте `tenantsecret`, а не `secret` |

Вопросы и сообщения об ошибках: <https://github.com/tym83/mnemosyne/issues>.
