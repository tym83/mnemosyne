# Каталог Mnemosyne для Cozystack

[English version](README.md)

Cozystack — платформа для построения облаков, и её тенанты заказывают приложения из каталога. Этот раздел репозитория добавляет туда Mnemosyne. Как её установить, написано в [INSTALL.ru.md](../INSTALL.ru.md), а эта страница нужна тем, кто работает над самим каталогом.

| Путь | Что там лежит |
|---|---|
| `repos/mnemosyne/packages` | То, что публикуется: чарты, описания приложений и общий список (`sources/mnemosyne.yaml`) |
| `repos/mnemosyne/packages/system/mnemosyne-cluster` | Ссылка на [charts/mnemosyne](../charts/mnemosyne/README.md), чарт самой мастерской |
| `images/` | Публичные образы: `controller`, `studio` и `site` со справочником и упражнениями. Что в них лежит, перечислено в [THIRD_PARTY.md](images/THIRD_PARTY.md) |
| `labs/` | Упражнения для браузера. `engine.py` выполняет в Pyodide код проекта, который прячет резервную копию и восстанавливает её. Партитуры для упражнений сочиняет `scores.py` при сборке сайта |
| `site/` | Собирает справочник из документов этого репозитория |
| `index/mnemosyne.yaml` | Запись для общего указателя каталогов |
| `tests/` | `e2e.sh` заказывает мастерскую в kind и восстанавливает кластер по её работам, `schools.py` записывает звук всех школ, `model.py` заменяет языковую модель |
| `tools/` | Команды, описанные ниже |

Заказ устанавливает мастерскую не в сам тенант, а в кластер Kubernetes этого тенанта. Мастерская сохраняет состояние целого кластера, и для этого ей нужны определения типов, класс приоритета и право читать все неймспейсы. В кластере самой платформы у тенанта ничего этого нет.

В `packaging/cozystack` лежит более раннее приложение, которое администратор встраивает в платформу. Оно тоже называется `Mnemosyne`, поэтому не устанавливайте оба на одну платформу.

`make gen` создаёт описания приложений из файла `values.schema.json` и логотипа каждого чарта. `make check` рендерит чарты, запускает `cozypkg validate` и сравнивает значения, которые записаны в двух местах. Кроме того, он намеренно нарушает каждое из проверяемых правил и убеждается, что проверка это замечает. Для работы нужны Helm, PyYAML и `cozypkg`, который скачивает `tools/cozypkg.sh <каталог>`.

Образы собираются один на основе другого, из корня репозитория:

```bash
R=ghcr.io/tym83/mnemosyne
docker build -f marketplace/images/controller/Containerfile -t $R/controller:dev .
docker build -f marketplace/images/studio/Containerfile --build-arg CONTROLLER=$R/controller:dev -t $R/studio:dev .
docker build -f marketplace/images/site/Containerfile --build-arg CONTROLLER=$R/controller:dev -t $R/site:dev .
```

С ними команда `tests/e2e.sh <имя кластера kind> <имя контейнера с реестром>` создаёт кластер и реестр и проверяет всё, что обещает [INSTALL.ru.md](../INSTALL.ru.md). Тесты в `labs/tests` сначала дают каждому упражнению неверные ответы, а затем верный. В `SITE` указывается адрес сайта или каталог с его файлами:

```bash
cd marketplace/labs/tests && pnpm install && pnpm exec playwright install chromium && SITE=<site> pnpm test
```

Workflow `catalog.yml` выполняет всё это для каждого pull request.

## Релиз

1. Укажите версию в `index/mnemosyne.yaml`, `INSTALL.md`, `INSTALL.ru.md` и в `Chart.yaml` каждого чарта. `make check` сверяет их все, кроме `INSTALL.ru.md`.
2. Слейте изменения и отправьте тег.
3. Выполните `gh workflow run publish.yml --ref main -f version=v0.3.1`. Этот workflow собирает образы, публикует и подписывает их, каталог и чарты и проверяет, что всё скачивается без учётной записи.

Новые пакеты GitHub создаёт закрытыми. Последний шаг будет завершаться с ошибкой, пока пакеты не сделают публичными, а это можно сделать только в их настройках на сайте. После этого перезапустите упавшее задание.

`images.yaml` собирает другие образы, `ghcr.io/tym83/mnemosyne-controller` и `mnemosyne-studio`. Они закрыты и содержат полный набор инструментов. Каталог их не меняет.
