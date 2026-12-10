# CogniDesk AI on AWS: ECR, ECS Fargate (frontend, backend, worker) in private subnets behind a NAT gateway, an ALB, ElastiCache Redis (TLS and a token), S3 for uploaded documents, Secrets Manager and CloudWatch.
# The database is Supabase PostgreSQL (with pgvector), outside AWS: its address arrives as var.database_url.
# Checked with `terraform validate` only: never planned or applied (CLAUDE.md 15.1).
terraform {
  required_version = ">= 1.11" # use_lockfile needs 1.10, write-only secret values 1.11
  required_providers {
    aws    = { source = "hashicorp/aws", version = ">= 5.87, < 6.0" } # write-only secret values
    random = { source = "hashicorp/random", version = "~> 3.7" }
  }
  backend "s3" {
    # The bucket and key come from -backend-config=backend.hcl (git-ignored).
    encrypt      = true
    use_lockfile = true # a lock object in the state bucket stops two applies running together
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { project = "cognidesk", environment = var.environment }
  }
}

locals {
  name    = "cognidesk-${var.environment}"
  is_prod = var.environment == "prod"
  # One NAT gateway outside prod (cheaper, one availability zone to lose); one per zone in prod.
  nat_count = local.is_prod ? 2 : 1

  backend_environment = [
    { name = "ENVIRONMENT", value = var.environment },
    { name = "DEMO_MODE", value = "false" },      # the cloud accepts passwords only
    { name = "RUN_MIGRATIONS", value = "false" }, # the pipeline migrates once; services only verify
    { name = "TRUSTED_PROXY_HOPS", value = "1" }, # one load balancer: the rate limit counts each real client
    { name = "CORS_ORIGINS", value = var.public_url },
    { name = "VECTOR_STORE", value = "pgvector" },
    { name = "WORKER_MODE", value = "queue" },
    { name = "DOCUMENT_STORAGE", value = "s3" },
    { name = "DOCUMENT_BUCKET", value = aws_s3_bucket.documents.bucket },
    { name = "AWS_DEFAULT_REGION", value = var.region },
    { name = "LLM_PROVIDER", value = var.llm_provider },
    { name = "LLM_BASE_URL", value = var.llm_base_url },
    { name = "LLM_MODEL", value = "euri-chat-smart" },
    { name = "LLM_MODEL_FAST", value = "euri-chat-fast" },
    { name = "LLM_MODEL_SMART", value = "euri-chat-smart" },
    { name = "LLM_MODEL_REASONING", value = "euri-reasoning" },
    { name = "EMBEDDING_PROVIDER", value = "euron" },
    { name = "EMBEDDING_MODEL", value = "euri-embedding" },
    { name = "EMBEDDING_DIMENSIONS", value = "1024" },
  ]

  backend_secrets = [
    { name = "LLM_API_KEY", valueFrom = aws_secretsmanager_secret.app["llm-api-key"].arn },
    { name = "JWT_SECRET", valueFrom = aws_secretsmanager_secret.app["jwt-secret"].arn },
    { name = "DATABASE_URL", valueFrom = aws_secretsmanager_secret.app["database-url"].arn },
    { name = "REDIS_URL", valueFrom = aws_secretsmanager_secret.app["redis-url"].arn }, # rediss:// with the access token
  ]

  log_options = {
    for service in ["frontend", "backend", "worker"] : service => {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-region        = var.region
        awslogs-stream-prefix = service
      }
    }
  }
}

data "aws_availability_zones" "available" {}

# ---- networking ----
# The load balancer sits in public subnets. Every task and the cache sit in private subnets with no
# public address; their outbound traffic (Supabase, the model API, ECR, Secrets Manager) leaves through a
# NAT gateway, whose fixed public address can be allowed in the Supabase network restrictions.
resource "aws_vpc" "main" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_hostnames = true
  tags                 = { Name = local.name }
}

resource "aws_subnet" "public" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 8, count.index)
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags              = { Name = "${local.name}-public-${count.index}" }
}

resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 8, 10 + count.index)
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags              = { Name = "${local.name}-private-${count.index}" }
}

resource "aws_internet_gateway" "gw" {
  vpc_id = aws_vpc.main.id
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.gw.id
  }
}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_eip" "nat" {
  count      = local.nat_count
  domain     = "vpc"
  depends_on = [aws_internet_gateway.gw]
}

resource "aws_nat_gateway" "main" {
  count         = local.nat_count
  allocation_id = aws_eip.nat[count.index].id
  subnet_id     = aws_subnet.public[count.index].id
  tags          = { Name = "${local.name}-${count.index}" }
}

resource "aws_route_table" "private" {
  count  = 2
  vpc_id = aws_vpc.main.id
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.main[min(count.index, local.nat_count - 1)].id
  }
}

resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private[count.index].id
}

# Document traffic to S3 stays on the AWS network and off the NAT gateway (no hourly charge).
resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.main.id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = aws_route_table.private[*].id
}

resource "aws_security_group" "lb" {
  name   = "${local.name}-lb"
  vpc_id = aws_vpc.main.id
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }
  ingress {
    description = "Plain HTTP, only to redirect to HTTPS"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }
}

resource "aws_security_group" "app" {
  name   = "${local.name}-app"
  vpc_id = aws_vpc.main.id
  ingress {
    from_port       = 3000
    to_port         = 3000
    protocol        = "tcp"
    security_groups = [aws_security_group.lb.id]
  }
  ingress {
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [aws_security_group.lb.id]
  }
}

# Egress is separate so the groups can refer to each other without a dependency loop.
resource "aws_vpc_security_group_egress_rule" "lb_to_app" {
  for_each                     = toset(["3000", "8000"])
  security_group_id            = aws_security_group.lb.id
  referenced_security_group_id = aws_security_group.app.id
  ip_protocol                  = "tcp"
  from_port                    = tonumber(each.key)
  to_port                      = tonumber(each.key)
}

resource "aws_vpc_security_group_egress_rule" "app_out" {
  for_each          = { https = 443, postgres = 5432 } # the model API, ECR, AWS APIs; Supabase
  security_group_id = aws_security_group.app.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = each.value
  to_port           = each.value
}

resource "aws_vpc_security_group_egress_rule" "app_to_redis" {
  security_group_id            = aws_security_group.app.id
  referenced_security_group_id = aws_security_group.data["redis"].id
  ip_protocol                  = "tcp"
  from_port                    = 6379
  to_port                      = 6379
}

# Cache: reachable from the application tasks only.
resource "aws_security_group" "data" {
  for_each = { redis = 6379 }
  name     = "${local.name}-${each.key}"
  vpc_id   = aws_vpc.main.id
  ingress {
    from_port       = each.value
    to_port         = each.value
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }
}

# ---- container registry ----
resource "aws_ecr_repository" "app" {
  for_each             = toset(["backend", "frontend"])
  name                 = "${local.name}-${each.key}"
  image_tag_mutability = "IMMUTABLE" # image tags are git SHAs, never overwritten
  force_delete         = !local.is_prod
  image_scanning_configuration {
    scan_on_push = true
  }
}

# Keep the 30 newest images (enough to roll back); older ones only cost storage.
resource "aws_ecr_lifecycle_policy" "app" {
  for_each   = aws_ecr_repository.app
  repository = each.value.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the 30 newest images"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 30 }
      action       = { type = "expire" }
    }]
  })
}

# ---- redis ----
# Encrypted in transit (TLS, so the application connects with rediss://), encrypted at rest and protected
# by an access token. The token is generated here and handed to the tasks inside the REDIS_URL secret.
resource "random_password" "redis" {
  length  = 40
  special = false # the token goes into a URL
}

resource "aws_elasticache_subnet_group" "redis" {
  name       = "${local.name}-redis"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "${local.name}-redis"
  description                = "CogniDesk AI queue, cache and rate limit"
  engine                     = "redis"
  engine_version             = "7.1"
  node_type                  = "cache.t4g.micro"
  num_cache_clusters         = 1
  port                       = 6379
  subnet_group_name          = aws_elasticache_subnet_group.redis.name
  security_group_ids         = [aws_security_group.data["redis"].id]
  transit_encryption_enabled = true
  at_rest_encryption_enabled = true
  auth_token                 = random_password.redis.result
  automatic_failover_enabled = false
}

# ---- uploaded documents, shared by the backend and the worker ----
data "aws_caller_identity" "current" {}

resource "aws_s3_bucket" "documents" {
  bucket        = "${local.name}-documents-${data.aws_caller_identity.current.account_id}"
  force_destroy = !local.is_prod
}

resource "aws_s3_bucket_public_access_block" "documents" {
  bucket                  = aws_s3_bucket.documents.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Refuse any request that is not encrypted in transit.
resource "aws_s3_bucket_policy" "documents_tls_only" {
  bucket     = aws_s3_bucket.documents.id
  depends_on = [aws_s3_bucket_public_access_block.documents]
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.documents.arn, "${aws_s3_bucket.documents.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

resource "aws_s3_bucket_server_side_encryption_configuration" "documents" {
  bucket = aws_s3_bucket.documents.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "documents" {
  bucket = aws_s3_bucket.documents.id
  versioning_configuration {
    status = local.is_prod ? "Enabled" : "Suspended"
  }
}

# What the running application may do: read, write and delete documents, nothing else.
resource "aws_iam_role" "app_task" {
  name                 = "${local.name}-task"
  permissions_boundary = var.permissions_boundary_arn == "" ? null : var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "documents" {
  name = "documents"
  role = aws_iam_role.app_task.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
      Resource = "${aws_s3_bucket.documents.arn}/*"
    }]
  })
}

# ---- secrets ----
# The three secrets you supply are written with write-only arguments: Terraform sends them to AWS and
# keeps them out of its state and out of saved plans. To change one, set the new TF_VAR_* value and raise
# TF_VAR_secrets_version (a repository variable in the pipeline). The Redis token is generated here, so it
# is in the state and in a saved plan: the pipeline encrypts the plan it stores.
resource "aws_secretsmanager_secret" "app" {
  for_each                = toset(["llm-api-key", "jwt-secret", "database-url", "redis-url"])
  name                    = "${local.name}/${each.key}"
  recovery_window_in_days = local.is_prod ? 30 : 0
}

resource "aws_secretsmanager_secret_version" "llm_api_key" {
  secret_id                = aws_secretsmanager_secret.app["llm-api-key"].id
  secret_string_wo         = var.llm_api_key
  secret_string_wo_version = var.secrets_version
}

resource "aws_secretsmanager_secret_version" "jwt_secret" {
  secret_id                = aws_secretsmanager_secret.app["jwt-secret"].id
  secret_string_wo         = var.jwt_secret
  secret_string_wo_version = var.secrets_version
}

resource "aws_secretsmanager_secret_version" "database_url" {
  secret_id                = aws_secretsmanager_secret.app["database-url"].id
  secret_string_wo         = var.database_url
  secret_string_wo_version = var.secrets_version
}

resource "aws_secretsmanager_secret_version" "redis_url" {
  secret_id     = aws_secretsmanager_secret.app["redis-url"].id
  secret_string = "rediss://:${random_password.redis.result}@${aws_elasticache_replication_group.redis.primary_endpoint_address}:6379/0"
}

# ---- monitoring ----
resource "aws_cloudwatch_log_group" "app" {
  name              = "/cognidesk/${var.environment}"
  retention_in_days = local.is_prod ? 90 : 14
}

# ---- load balancer ----
resource "aws_lb" "main" {
  name               = local.name
  load_balancer_type = "application"
  subnets            = aws_subnet.public[*].id
  security_groups    = [aws_security_group.lb.id]

  drop_invalid_header_fields = true
  enable_deletion_protection = local.is_prod
}

resource "aws_lb_target_group" "frontend" {
  name                 = "${local.name}-web"
  port                 = 3000
  protocol             = "HTTP"
  target_type          = "ip"
  vpc_id               = aws_vpc.main.id
  deregistration_delay = 30
  health_check {
    path                = "/api/health"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    interval            = 15
  }
}

resource "aws_lb_target_group" "backend" {
  name                 = "${local.name}-api"
  port                 = 8000
  protocol             = "HTTP"
  target_type          = "ip"
  vpc_id               = aws_vpc.main.id
  deregistration_delay = 30
  health_check {
    path                = "/health/live"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    interval            = 15
  }
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.main.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.certificate_arn
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.frontend.arn
  }

  lifecycle {
    precondition {
      condition     = startswith(var.certificate_arn, "arn:aws:acm:${var.region}:")
      error_message = "Set TF_VAR_certificate_arn to an ACM certificate in ${var.region}, the region of the load balancer."
    }
  }
}

resource "aws_lb_listener" "http_redirect" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"
  default_action {
    type = "redirect"
    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }
}

# API paths go to the backend; /api/health stays with the frontend.
resource "aws_lb_listener_rule" "backend" {
  listener_arn = aws_lb_listener.https.arn
  priority     = 10
  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend.arn
  }
  condition {
    path_pattern {
      values = ["/api/v1/*", "/health", "/health/*", "/openapi.json"]
    }
  }
}

# ---- compute ----
resource "aws_ecs_cluster" "main" {
  name = local.name
}

resource "aws_iam_role" "task_execution" {
  name                 = "${local.name}-exec"
  permissions_boundary = var.permissions_boundary_arn == "" ? null : var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "task_execution" {
  role       = aws_iam_role.task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "read_secrets" {
  name = "read-app-secrets"
  role = aws_iam_role.task_execution.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "secretsmanager:GetSecretValue"
      Resource = [for secret in aws_secretsmanager_secret.app : secret.arn]
    }]
  })
}

# The backend and the worker run the same image; only the command differs.
resource "aws_ecs_task_definition" "python" {
  for_each                 = toset(["backend", "worker"])
  family                   = "${local.name}-${each.key}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.task_execution.arn
  task_role_arn            = aws_iam_role.app_task.arn

  container_definitions = jsonencode([merge(
    {
      name             = each.key
      image            = "${aws_ecr_repository.app["backend"].repository_url}:${var.image_tag}"
      essential        = true
      environment      = local.backend_environment
      secrets          = local.backend_secrets
      logConfiguration = local.log_options[each.key]
    },
    each.key == "backend"
    ? { portMappings = [{ containerPort = 8000 }], command = null }
    : { portMappings = [], command = ["python", "-m", "app.worker"] }
  )])
}

resource "aws_ecs_task_definition" "frontend" {
  family                   = "${local.name}-frontend"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.task_execution.arn
  container_definitions = jsonencode([{
    name             = "frontend"
    image            = "${aws_ecr_repository.app["frontend"].repository_url}:${var.image_tag}"
    essential        = true
    portMappings     = [{ containerPort = 3000 }]
    logConfiguration = local.log_options["frontend"]
  }])
}

resource "aws_ecs_service" "backend" {
  name            = "backend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.python["backend"].arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"
  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = false
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "backend"
    container_port   = 8000
  }

  wait_for_steady_state              = true
  health_check_grace_period_seconds  = 300
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200
  deployment_circuit_breaker {
    enable   = true
    rollback = true # a release whose tasks never become healthy is undone by ECS itself
  }

  depends_on = [
    aws_lb_listener_rule.backend,
    aws_iam_role_policy.documents,
    aws_iam_role_policy.read_secrets,
    aws_secretsmanager_secret_version.llm_api_key,
    aws_secretsmanager_secret_version.jwt_secret,
    aws_secretsmanager_secret_version.database_url,
    aws_secretsmanager_secret_version.redis_url,
    aws_nat_gateway.main,
  ]

  lifecycle {
    precondition {
      condition     = startswith(var.public_url, "https://")
      error_message = "Set TF_VAR_public_url to the https address users will open."
    }
  }
}

resource "aws_ecs_service" "worker" {
  name            = "worker"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.python["worker"].arn
  desired_count   = 1
  launch_type     = "FARGATE"

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = false
  }
  # The backend creates the tables first.
  depends_on = [aws_ecs_service.backend, aws_nat_gateway.main]
}

resource "aws_ecs_service" "frontend" {
  name            = "frontend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.frontend.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"
  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = false
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.frontend.arn
    container_name   = "frontend"
    container_port   = 3000
  }

  wait_for_steady_state              = true
  health_check_grace_period_seconds  = 300
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200
  deployment_circuit_breaker {
    enable   = true
    rollback = true # a release whose tasks never become healthy is undone by ECS itself
  }
  depends_on = [aws_lb_listener.https, aws_iam_role_policy_attachment.task_execution, aws_nat_gateway.main]
}

# ---- alarms ----
resource "aws_sns_topic" "alarms" {
  name = "${local.name}-alarms"
}

resource "aws_sns_topic_subscription" "alarm_email" {
  count     = var.alarm_email == "" ? 0 : 1
  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alarm_email
}

resource "aws_cloudwatch_metric_alarm" "target_5xx" {
  for_each            = { backend = aws_lb_target_group.backend, frontend = aws_lb_target_group.frontend }
  alarm_name          = "${local.name}-${each.key}-5xx"
  namespace           = "AWS/ApplicationELB"
  metric_name         = "HTTPCode_Target_5XX_Count"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 10
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  dimensions          = { LoadBalancer = aws_lb.main.arn_suffix, TargetGroup = each.value.arn_suffix }
  alarm_actions       = [aws_sns_topic.alarms.arn]
}

resource "aws_cloudwatch_metric_alarm" "unhealthy_hosts" {
  for_each            = { backend = aws_lb_target_group.backend, frontend = aws_lb_target_group.frontend }
  alarm_name          = "${local.name}-${each.key}-unhealthy"
  namespace           = "AWS/ApplicationELB"
  metric_name         = "UnHealthyHostCount"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  dimensions          = { LoadBalancer = aws_lb.main.arn_suffix, TargetGroup = each.value.arn_suffix }
  alarm_actions       = [aws_sns_topic.alarms.arn]
}
