output "transfer_bucket" {
  value = aws_s3_bucket.transfer.bucket
}

output "run" {
  description = "Run each task once, in this order, and wait for it to stop (docs/DEPLOYMENT.md#replacing-ffs-pe-eval)."
  value = { for k, db in { dump = var.source_database, restore = var.target_database } : k => join(" ", [
    "aws ecs run-task --cluster ${db.cluster} --task-definition ${aws_ecs_task_definition.copy[k].family} --launch-type FARGATE",
    "--network-configuration 'awsvpcConfiguration={subnets=[${join(",", db.subnets)}],securityGroups=[${db.security_group}],assignPublicIp=${db.assign_public_ip ? "ENABLED" : "DISABLED"}}'",
    "--query 'tasks[0].taskArn' --output text",
  ]) }
}
