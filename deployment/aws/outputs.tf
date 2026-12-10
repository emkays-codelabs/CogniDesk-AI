output "load_balancer_dns" { value = aws_lb.main.dns_name }
output "backend_registry" { value = aws_ecr_repository.app["backend"].repository_url }
output "frontend_registry" { value = aws_ecr_repository.app["frontend"].repository_url }
output "documents_bucket" { value = aws_s3_bucket.documents.bucket }
output "nat_public_ips" {
  description = "Fixed outbound addresses of the tasks: allow these in the Supabase network restrictions."
  value       = aws_eip.nat[*].public_ip
}
