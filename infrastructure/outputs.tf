output "api_url" {
  value = aws_apigatewayv2_api.tracker.api_endpoint
}
output "devices_table" {
  value = aws_dynamodb_table.tracker["devices"].name
}
output "positions_table" {
  value = aws_dynamodb_table.tracker["positions"].name
}
output "alerts_table" {
  value = aws_dynamodb_table.tracker["alerts"].name
}
output "user_pool_id" {
  value = aws_cognito_user_pool.owners.id
}
output "user_pool_client_id" {
  value = aws_cognito_user_pool_client.dashboard.id
}
output "cognito_domain" {
  value = "https://${aws_cognito_user_pool_domain.login.domain}.auth.${var.aws_region}.amazoncognito.com"
}
output "frontend_environment" {
  value = {
    VITE_API_URL           = aws_apigatewayv2_api.tracker.api_endpoint
    VITE_DEVICE_ID         = "h6"
    VITE_LOCAL_AUTH        = "false"
    VITE_COGNITO_AUTHORITY = "https://${aws_cognito_user_pool.owners.endpoint}"
    VITE_COGNITO_CLIENT_ID = aws_cognito_user_pool_client.dashboard.id
    VITE_COGNITO_DOMAIN    = "https://${aws_cognito_user_pool_domain.login.domain}.auth.${var.aws_region}.amazoncognito.com"
  }
}
