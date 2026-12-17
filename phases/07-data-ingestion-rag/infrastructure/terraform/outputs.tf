output "phase" {
  value = "07-data-ingestion-rag"
}

output "raw_documents_bucket" {
  value = aws_s3_bucket.raw_documents.bucket
}

output "opensearch_endpoint" {
  value = var.enable_aws_opensearch ? aws_opensearch_domain.rag_index[0].endpoint : "local-inmemory-cosine (OpenSearch gated off locally)"
}
