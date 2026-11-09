data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}

locals {
  name = "h6-${var.environment}"
  tables = {
    devices   = { historical = false }
    positions = { historical = true }
    alerts    = { historical = true }
  }
  functions = toset(["ingestion", "dashboard"])
  routes = {
    "GET /v1/devices"                       = "dashboard"
    "POST /v1/devices/claim"                = "dashboard"
    "PUT /v1/devices/{deviceId}/profile"    = "dashboard"
    "POST /v1/devices/{deviceId}/positions" = "ingestion"
    "GET /v1/devices/{deviceId}/status"     = "dashboard"
    "GET /v1/devices/{deviceId}/positions"  = "dashboard"
    "GET /v1/devices/{deviceId}/alerts"     = "dashboard"
    "PUT /v1/devices/{deviceId}/config"     = "dashboard"
  }
}

resource "aws_dynamodb_table" "tracker" {
  for_each     = local.tables
  name         = "${local.name}-${each.key}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "device_id"
  range_key    = each.value.historical ? "sk" : null
  attribute {
    name = "device_id"
    type = "S"
  }
  dynamic "attribute" {
    for_each = each.value.historical ? [1] : []
    content {
      name = "sk"
      type = "S"
    }
  }
  dynamic "attribute" {
    for_each = each.value.historical ? [] : [1]
    content {
      name = "owner_sub"
      type = "S"
    }
  }
  dynamic "global_secondary_index" {
    for_each = each.value.historical ? [] : [1]
    content {
      name            = "owner-devices"
      hash_key        = "owner_sub"
      projection_type = "KEYS_ONLY"
    }
  }
  dynamic "ttl" {
    for_each = each.value.historical ? [1] : []
    content {
      attribute_name = "expires_at"
      enabled        = true
    }
  }
  point_in_time_recovery {
    enabled = !each.value.historical
  }
  server_side_encryption {
    enabled = true
  }
  deletion_protection_enabled = true
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_cognito_user_pool" "owners" {
  name                     = "${local.name}-owners"
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  deletion_protection      = "ACTIVE"
  admin_create_user_config {
    allow_admin_create_user_only = false
  }
  password_policy {
    minimum_length    = 14
    require_lowercase = true
    require_uppercase = true
    require_numbers   = true
    require_symbols   = true
  }
  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_cognito_user_pool_client" "dashboard" {
  name                                 = "${local.name}-dashboard"
  user_pool_id                         = aws_cognito_user_pool.owners.id
  generate_secret                      = false
  prevent_user_existence_errors        = "ENABLED"
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["${var.dashboard_origin}/"]
  logout_urls                          = ["${var.dashboard_origin}/"]
  access_token_validity                = 1
  id_token_validity                    = 1
  refresh_token_validity               = 7
  token_validity_units {
    access_token  = "hours"
    id_token      = "hours"
    refresh_token = "days"
  }
}

resource "aws_cognito_user_pool_domain" "login" {
  domain       = coalesce(var.cognito_domain_prefix, "${local.name}-${data.aws_caller_identity.current.account_id}-${var.aws_region}")
  user_pool_id = aws_cognito_user_pool.owners.id
}

# Package only the Lambda source; credentials, local adapters and tests never enter the ZIP.
data "archive_file" "backend" {
  type        = "zip"
  source_file = "${path.module}/../backend/app/handler.py"
  output_path = "${path.module}/.build/backend.zip"
}

resource "aws_cloudwatch_log_group" "lambda" {
  for_each          = local.functions
  name              = "/aws/lambda/${local.name}-${each.key}"
  retention_in_days = 30
}

resource "aws_iam_role" "lambda" {
  for_each = local.functions
  name     = "${local.name}-${each.key}"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy" "lambda" {
  for_each = local.functions
  name     = "tracker-runtime"
  role     = aws_iam_role.lambda[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = ["${aws_cloudwatch_log_group.lambda[each.key].arn}:*"]
      },
      {
        Effect   = "Allow"
        Action   = each.key == "ingestion" ? ["dynamodb:GetItem", "dynamodb:UpdateItem", "dynamodb:ConditionCheckItem"] : ["dynamodb:GetItem", "dynamodb:UpdateItem"]
        Resource = [aws_dynamodb_table.tracker["devices"].arn]
      }
      ], each.key == "ingestion" ? [
      { Effect = "Allow", Action = ["dynamodb:GetItem", "dynamodb:PutItem"], Resource = [aws_dynamodb_table.tracker["positions"].arn] },
      { Effect = "Allow", Action = ["dynamodb:PutItem"], Resource = [aws_dynamodb_table.tracker["alerts"].arn] }
      ] : [
      { Effect = "Allow", Action = ["dynamodb:Query"], Resource = [aws_dynamodb_table.tracker["positions"].arn, aws_dynamodb_table.tracker["alerts"].arn, "${aws_dynamodb_table.tracker["devices"].arn}/index/owner-devices"] }
    ])
  })
}

resource "aws_lambda_function" "api" {
  for_each         = local.functions
  function_name    = "${local.name}-${each.key}"
  role             = aws_iam_role.lambda[each.key].arn
  runtime          = "python3.13"
  architectures    = ["arm64"]
  handler          = "handler.handler"
  filename         = data.archive_file.backend.output_path
  source_code_hash = data.archive_file.backend.output_base64sha256
  memory_size      = 256
  timeout          = 29
  environment {
    variables = {
      DEVICES_TABLE   = aws_dynamodb_table.tracker["devices"].name
      POSITIONS_TABLE = aws_dynamodb_table.tracker["positions"].name
      ALERTS_TABLE    = aws_dynamodb_table.tracker["alerts"].name
    }
  }
  depends_on = [aws_iam_role_policy.lambda, aws_cloudwatch_log_group.lambda]
}

resource "aws_apigatewayv2_api" "tracker" {
  name          = local.name
  protocol_type = "HTTP"
  cors_configuration {
    allow_origins = [var.dashboard_origin]
    allow_headers = ["authorization", "content-type"]
    allow_methods = ["GET", "POST", "PUT"]
    max_age       = 3600
  }
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.tracker.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_burst_limit = 20
    throttling_rate_limit  = 10
  }
}

resource "aws_apigatewayv2_authorizer" "owner" {
  api_id           = aws_apigatewayv2_api.tracker.id
  name             = "owner-jwt"
  authorizer_type  = "JWT"
  identity_sources = ["$request.header.Authorization"]
  jwt_configuration {
    issuer   = "https://${aws_cognito_user_pool.owners.endpoint}"
    audience = [aws_cognito_user_pool_client.dashboard.id]
  }
}

resource "aws_apigatewayv2_integration" "lambda" {
  for_each               = local.functions
  api_id                 = aws_apigatewayv2_api.tracker.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api[each.key].invoke_arn
  payload_format_version = "2.0"
  timeout_milliseconds   = 30000
}

resource "aws_apigatewayv2_route" "api" {
  for_each             = local.routes
  api_id               = aws_apigatewayv2_api.tracker.id
  route_key            = each.key
  target               = "integrations/${aws_apigatewayv2_integration.lambda[each.value].id}"
  authorization_type   = each.value == "dashboard" ? "JWT" : "NONE"
  authorizer_id        = each.value == "dashboard" ? aws_apigatewayv2_authorizer.owner.id : null
  authorization_scopes = each.value == "dashboard" ? ["openid"] : null
}

resource "aws_lambda_permission" "gateway" {
  for_each      = local.routes
  statement_id  = "Gateway-${substr(sha256(each.key), 0, 12)}"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api[each.value].function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.tracker.execution_arn}/*/${replace(split(" ", each.key)[0], " ", "")}/${replace(trimprefix(split(" ", each.key)[1], "/"), "{deviceId}", "*")}"
}
