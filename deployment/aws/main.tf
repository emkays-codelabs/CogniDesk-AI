# CogniDesk AI on AWS: ECR, ECS Fargate (frontend, backend, worker), an ALB, RDS PostgreSQL (pgvector),
# ElastiCache Redis, S3 for uploaded documents, Secrets Manager and CloudWatch.
# Checked with `terraform validate` only: never planned or applied (CLAUDE.md 15.1).
terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
  backend "s3" {} # configured with -backend-config=backend.hcl (git-ignored)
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

  backend_environment = [
    { name = "ENVIRONMENT", value = var.environment },
    { name = "DEMO_MODE", value = tostring(var.demo_mode) },
    { name = "CORS_ORIGINS", value = var.public_url },
    { name = "REDIS_URL", value = "redis://${aws_elasticache_cluster.redis.cache_nodes[0].address}:6379/0" },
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
# Public subnets without a NAT gateway: tasks get a public address to pull images and call the model,
# and security groups let only the load balancer reach them.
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

resource "aws_security_group" "lb" {
  name   = "${local.name}-lb"
  vpc_id = aws_vpc.main.id
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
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
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Database and cache: reachable from the application tasks only.
resource "aws_security_group" "data" {
  for_each = { postgres = 5432, redis = 6379 }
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
  image_scanning_configuration {
    scan_on_push = true
  }
}

# ---- database ----
resource "aws_db_subnet_group" "main" {
  name       = local.name
  subnet_ids = aws_subnet.public[*].id
}

resource "aws_db_instance" "postgres" {
  identifier                = local.name
  engine                    = "postgres"
  engine_version            = "16"
  instance_class            = local.is_prod ? "db.t4g.small" : "db.t4g.micro"
  allocated_storage         = 20
  storage_encrypted         = true
  db_name                   = "cognidesk"
  username                  = "cognidesk"
  password                  = var.db_password
  db_subnet_group_name      = aws_db_subnet_group.main.name
  vpc_security_group_ids    = [aws_security_group.data["postgres"].id]
  publicly_accessible       = false
  multi_az                  = local.is_prod
  backup_retention_period   = local.is_prod ? 7 : 1
  deletion_protection       = local.is_prod
  skip_final_snapshot       = !local.is_prod
  final_snapshot_identifier = local.is_prod ? "${local.name}-final" : null

  lifecycle {
    precondition {
      condition     = length(var.db_password) >= 16
      error_message = "Set TF_VAR_db_password to at least 16 characters."
    }
  }
}

# ---- redis ----
resource "aws_elasticache_subnet_group" "redis" {
  name       = "${local.name}-redis"
  subnet_ids = aws_subnet.public[*].id
}

resource "aws_elasticache_cluster" "redis" {
  cluster_id         = "${local.name}-redis"
  engine             = "redis"
  node_type          = "cache.t4g.micro"
  num_cache_nodes    = 1
  port               = 6379
  subnet_group_name  = aws_elasticache_subnet_group.redis.name
  security_group_ids = [aws_security_group.data["redis"].id]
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
  name = "${local.name}-task"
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
resource "aws_secretsmanager_secret" "app" {
  for_each                = toset(["llm-api-key", "jwt-secret", "database-url"])
  name                    = "${local.name}/${each.key}"
  recovery_window_in_days = local.is_prod ? 30 : 0
}

resource "aws_secretsmanager_secret_version" "llm_api_key" {
  secret_id     = aws_secretsmanager_secret.app["llm-api-key"].id
  secret_string = var.llm_api_key
}

resource "aws_secretsmanager_secret_version" "jwt_secret" {
  secret_id     = aws_secretsmanager_secret.app["jwt-secret"].id
  secret_string = var.jwt_secret

  lifecycle {
    precondition {
      condition     = length(var.jwt_secret) >= 32
      error_message = "Set TF_VAR_jwt_secret to at least 32 characters."
    }
  }
}

resource "aws_secretsmanager_secret_version" "database_url" {
  secret_id     = aws_secretsmanager_secret.app["database-url"].id
  secret_string = "postgresql+asyncpg://cognidesk:${urlencode(var.db_password)}@${aws_db_instance.postgres.endpoint}/cognidesk"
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

  lifecycle {
    precondition {
      condition     = !var.demo_mode || !contains(var.allowed_cidrs, "0.0.0.0/0")
      error_message = "demo_mode lets anyone sign in as admin: limit allowed_cidrs to your own addresses."
    }
  }
}

resource "aws_lb_target_group" "frontend" {
  name        = "${local.name}-web"
  port        = 3000
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = aws_vpc.main.id
  health_check {
    path = "/api/health"
  }
}

resource "aws_lb_target_group" "backend" {
  name        = "${local.name}-api"
  port        = 8000
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = aws_vpc.main.id
  health_check {
    path = "/health/live"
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
  name = "${local.name}-exec"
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
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = true
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "backend"
    container_port   = 8000
  }

  depends_on = [
    aws_lb_listener_rule.backend,
    aws_iam_role_policy.documents,
    aws_iam_role_policy.read_secrets,
    aws_secretsmanager_secret_version.llm_api_key,
    aws_secretsmanager_secret_version.jwt_secret,
    aws_secretsmanager_secret_version.database_url,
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
  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = true
  }
  # The backend creates the tables first.
  depends_on = [aws_ecs_service.backend]
}

resource "aws_ecs_service" "frontend" {
  name            = "frontend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.frontend.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"
  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = true
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.frontend.arn
    container_name   = "frontend"
    container_port   = 3000
  }
  depends_on = [aws_lb_listener.https, aws_iam_role_policy_attachment.task_execution]
}
