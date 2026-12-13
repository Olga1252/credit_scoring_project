# Credit Scoring MLOps Project

Это итоговый учебный проект по развёртыванию модели кредитного скоринга.

Основной задачей было не только обучить модель, но и собрать полный процесс: подготовку данных, экспорт модели, API, контейнеризацию, инфраструктуру, CI/CD и мониторинг.

Модель прогнозирует вероятность дефолта клиента по кредитной карте в следующем месяце.

## Данные

Использован датасет Default of Credit Card Clients из UCI Machine Learning Repository.

В исходных данных:

- 30 000 клиентов;
- 23 входных признака;
- идентификатор клиента;
- целевая переменная `default.payment.next.month`.

Значения целевой переменной:

- `0` — дефолта не было;
- `1` — произошёл дефолт.

Данные разделены на обучающую и тестовую части в пропорции 80/20 со стратификацией:

- train: 24 000 строк;
- test: 6 000 строк.

## Что реализовано

В проекте я последовательно сделала:

- проверку и подготовку данных;
- расчёт дополнительных признаков;
- обучение нейронной сети на PyTorch;
- экспорт модели в ONNX;
- проверку совпадения предсказаний PyTorch и ONNX;
- квантование и CPU/GPU-бенчмарки;
- DVC-пайплайн;
- FastAPI для получения прогнозов;
- отдельные Docker-образы backend и frontend;
- Kubernetes-манифесты;
- Terraform-конфигурацию для Yandex Cloud;
- проверки и сборку через GitHub Actions;
- мониторинг через Prometheus, Grafana и Evidently.

## Результаты модели

Для нейронной сети на тестовой выборке получены следующие результаты:

| Метрика | Значение |
|---|---:|
| ROC AUC | 0.7733 |
| Precision | 0.4571 |
| Recall | 0.5976 |
| F1 | 0.5180 |

Модель была экспортирована в ONNX. При проверке на 6 000 объектах совпадение классов PyTorch и ONNX составило 100%.

В API используется ONNX FP32. В проведённом CPU-бенчмарке этот вариант оказался быстрее квантованной модели на небольших пакетах данных.

## Структура проекта

```text
data/                       данные
models/                     локальные артефакты обучения
src/api/                    FastAPI и ONNX inference
src/data/                   подготовка и проверка данных
src/features/               feature engineering
src/models/                 обучение, экспорт и бенчмарки
src/monitoring/             формирование отчёта Evidently
deployment/docker/          Dockerfile backend и frontend
deployment/kubernetes/      Kubernetes-манифесты
deployment/monitoring/      Prometheus и Grafana
infrastructure/             Terraform
tests/                      автоматические тесты
reports/                    результаты и отчёты
```

## Быстрый запуск через Docker

Понадобится установленный и запущенный Docker Desktop.

```powershell
git clone https://github.com/Olga1252/credit_scoring_project.git
cd credit_scoring_project

docker compose -f docker-compose.monitoring.yml up -d --build
```

После запуска доступны:

- frontend: http://127.0.0.1:8080
- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3000

Локальные данные для входа в Grafana:

```text
login: admin
password: admin
```

Остановка:

```powershell
docker compose -f docker-compose.monitoring.yml down
```

## Локальная установка и тесты

Команды рассчитаны на Windows PowerShell и Python 3.12.

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python -m pip install -r requirements-api.txt
```

Проверки:

```powershell
python -m black --check src tests
python -m flake8 src tests
python -m pytest -q
```

На момент завершения проекта выполняются 16 тестов.

## API

Локальный запуск без Docker:

```powershell
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Основные адреса:

- `/health` — состояние API;
- `/ready` — готовность ONNX-модели;
- `/predict` — получение прогноза;
- `/metrics` — метрики Prometheus;
- `/docs` — Swagger.

API принимает 23 исходных признака клиента. Дополнительные признаки рассчитываются внутри сервиса.

Пример ответа:

```json
{
  "predicted_class": 0,
  "default_probability": 0.3219,
  "model_name": "credit-scoring-nn",
  "model_version": "1.0.0"
}
```

## Мониторинг

Prometheus получает технические метрики FastAPI:

- количество запросов;
- коды ответов;
- время обработки;
- количество прогнозов;
- распределение вероятностей;
- готовность модели.

Grafana показывает эти показатели на дашборде `Credit Scoring MLOps`.

Evidently используется отдельно для сравнения обучающей и текущей выборок. Для него создано отдельное окружение из-за различий в версиях Pandas.

```powershell
py -3.12 -m venv .venv-monitoring
.\.venv-monitoring\Scripts\python.exe -m pip install -r requirements-monitoring.txt

.\.venv-monitoring\Scripts\python.exe -m src.monitoring.generate_drift_report
```

В демонстрационном сценарии Evidently обнаружил дрейф в 8 из 23 признаков. Доля изменившихся признаков составила 0.348 при пороге 0.3.

Более подробные команды находятся в [документации мониторинга](docs/MONITORING.md).

## Инфраструктура

Terraform-конфигурация включает:

- VPC;
- Object Storage;
- Managed Kubernetes;
- IAM;
- security groups;
- logging и monitoring.

Конфигурации `bootstrap`, `staging` и `production` прошли `terraform validate`.

Реальные облачные ресурсы не создавались, так как для этого нужны аккаунт Yandex Cloud, платёжный профиль и сервисный ключ.

## CI/CD

GitHub Actions автоматически выполняет:

- Black;
- flake8;
- pytest;
- сборку backend и frontend;
- запуск контейнеров;
- smoke-тест API.

Также добавлены ручные workflow для публикации образов в GitHub Container Registry и развёртывания в Kubernetes после подключения кластера.

## Ограничения

Это учебный проект, а не система для принятия реальных кредитных решений.

Основные ограничения:

- используется исторический датасет одной группы клиентов;
- не проводилась отдельная проверка fairness;
- порог классификации не оптимизировался под стоимость банковских ошибок;
- DVC remote не настроен;
- облачная инфраструктура подготовлена, но фактически не развёрнута;
- автоматическое переобучение при обнаружении дрейфа не реализовано.
