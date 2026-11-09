mock_provider "aws" {
  override_during = plan
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
  mock_resource "aws_iam_role" {
    override_during = plan
    defaults        = { arn = "arn:aws:iam::123456789012:role/mock-tracker" }
  }
  mock_resource "aws_dynamodb_table" {
    override_during = plan
    defaults        = { arn = "arn:aws:dynamodb:us-west-2:123456789012:table/mock-tracker" }
  }
  mock_resource "aws_cloudwatch_log_group" {
    override_during = plan
    defaults        = { arn = "arn:aws:logs:us-west-2:123456789012:log-group:mock-tracker" }
  }
  mock_resource "aws_apigatewayv2_api" {
    defaults = { execution_arn = "arn:aws:execute-api:us-west-2:123456789012:mockapi" }
  }
  mock_resource "aws_lambda_function" {
    defaults = {
      arn        = "arn:aws:lambda:us-west-2:123456789012:function:mock-tracker"
      invoke_arn = "arn:aws:apigateway:us-west-2:lambda:path/2015-03-31/functions/arn:aws:lambda:us-west-2:123456789012:function:mock-tracker/invocations"
    }
  }
  mock_resource "aws_cognito_user_pool" {
    defaults = {
      id       = "us-west-2_mockPool"
      endpoint = "cognito-idp.us-west-2.amazonaws.com/us-west-2_mockPool"
    }
  }
}

variables {
  dashboard_origin = "https://tracker.example.com"
}

run "security_boundaries" {
  command = plan
  assert {
    condition     = length(aws_dynamodb_table.tracker["devices"].ttl) == 0 && aws_dynamodb_table.tracker["positions"].ttl[0].enabled && aws_dynamodb_table.tracker["alerts"].ttl[0].enabled
    error_message = "Latest device state must outlive history; history tables must enable TTL."
  }
  assert {
    condition     = alltrue([for key, route in aws_apigatewayv2_route.api : route.authorization_type == (key == "POST /v1/devices/{deviceId}/positions" ? "NONE" : "JWT")])
    error_message = "Dashboard routes require JWT; device ingestion uses separate handler authentication."
  }
  assert {
    condition     = aws_cognito_user_pool_client.dashboard.generate_secret == false && aws_cognito_user_pool_client.dashboard.allowed_oauth_flows == toset(["code"])
    error_message = "The browser must use a public OAuth authorization-code client."
  }
  assert {
    condition     = alltrue([for fn in aws_lambda_function.api : fn.runtime == "python3.13" && fn.architectures == tolist(["arm64"]) && length(fn.vpc_config) == 0])
    error_message = "Use Python 3.13 ARM64 Lambda without a costly VPC."
  }
  assert {
    condition     = aws_apigatewayv2_api.tracker.cors_configuration[0].allow_origins == toset([var.dashboard_origin])
    error_message = "CORS must restrict the dashboard origin."
  }
}

run "reject_insecure_origin" {
  command = plan
  variables {
    dashboard_origin = "http://tracker.example.com"
  }
  expect_failures = [var.dashboard_origin]
}

run "runtime_permissions" {
  command = plan
  assert {
    condition = alltrue([
      for statement in jsondecode(aws_iam_role_policy.lambda["dashboard"].policy).Statement :
      !contains(statement.Action, "dynamodb:PutItem") && !contains(statement.Action, "dynamodb:Scan") && !contains(statement.Action, "dynamodb:*")
    ])
    error_message = "Dashboard must not write position/alert history or scan DynamoDB."
  }
  assert {
    condition = alltrue([
      for statement in jsondecode(aws_iam_role_policy.lambda["ingestion"].policy).Statement :
      !contains(statement.Action, "dynamodb:Query") && !contains(statement.Action, "dynamodb:Scan") && !contains(statement.Action, "dynamodb:*")
    ])
    error_message = "Device ingestion must not read dashboard history or scan DynamoDB."
  }
  assert {
    condition = alltrue(flatten([
      for policy in aws_iam_role_policy.lambda : [
        for statement in jsondecode(policy.policy).Statement : [
          for resource in statement.Resource : resource != "*"
        ]
      ]
    ]))
    error_message = "Runtime IAM must scope every statement to named table or log resources."
  }
}
