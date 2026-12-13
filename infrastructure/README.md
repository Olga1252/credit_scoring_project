# Cloud Infrastructure

Terraform-конфигурация создаёт инфраструктуру кредитной
скоринговой платформы в Yandex Cloud.

## Структура

- `bootstrap` — Object Storage и service account для remote state;
- `environments/staging` — тестовое окружение;
- `environments/production` — отказоустойчивое production-окружение;
- `modules/vpc` — сеть и подсети;
- `modules/storage` — Object Storage, versioning и KMS;
- `modules/kubernetes` — Managed Kubernetes, CPU/GPU node groups,
  IAM и security groups;
- `modules/monitoring` — Cloud Logging и Monitoring dashboard.

## Архитектура окружений

### Staging

- один Kubernetes master;
- от 1 до 3 CPU nodes;
- preemptible nodes;
- GPU nodes отключены;
- срок хранения логов — 7 дней.

### Production

- Kubernetes master в трёх зонах;
- от 3 до 10 CPU nodes;
- распределение nodes по трём зонам;
- versioning и KMS-шифрование Object Storage;
- срок хранения логов — 30 дней;
- GPU node group описана, но отключена по результатам benchmark.

## Безопасность

- отдельные service accounts для control plane и worker nodes;
- доступ к Kubernetes API ограничивается `admin_cidrs`;
- публичный доступ к Object Storage отключён;
- Kubernetes secrets и объекты в buckets защищены KMS;
- Terraform state и реальные `tfvars` исключены из Git;
- audit logs отправляются в отдельную Cloud Logging group.

## Локальная проверка

Проверка staging:

```powershell
cd infrastructure/environments/staging
terraform init -backend=false
terraform validate