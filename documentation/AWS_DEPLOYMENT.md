# R2S HRMS Cloud — AWS Production Deployment Architecture

## 1. Network & Security Topology
- **VPC**: Multi-AZ VPC with public subnets (ALB / NAT Gateway) and private subnets (ECS/EC2 App, Celery Workers, RDS PostgreSQL, ElastiCache Redis).
- **RDS PostgreSQL**: Deployed in private isolated subnets (`PubliclyAccessible = false`). Security group allows inbound port `5432` strictly from the Application & Celery security groups.
- **Connection Pooling & RLS**: `CONN_MAX_AGE = 0` in Django and transaction-local `set_config('app.current_tenant_id', ..., true)` ensure zero tenant leakage across pooled connections.

## 2. Secrets & Storage
- **AWS Secrets Manager**: Stores `DJANGO_SECRET_KEY`, `DB_PASSWORD`, `REDIS_URL`, `RAZORPAY_KEY_SECRET`, and SMTP credentials.
- **AWS S3**: Private bucket (`default_acl = "private"`, `querystring_auth = True`) for company logos and employee documents.
- **AWS CloudWatch**: Structured JSON logs from Gunicorn, Django, and Celery workers shipped to CloudWatch Log Groups.
- **Automated Backups**: RDS automated daily snapshots (7–35 day retention) with point-in-time recovery enabled.
