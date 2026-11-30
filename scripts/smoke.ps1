$ErrorActionPreference = "Stop"

$ApiUrl = if ($env:API_URL) { $env:API_URL } else { "http://localhost:8000" }
$WebUrl = if ($env:WEB_URL) { $env:WEB_URL } else { "http://localhost:3000" }

Write-Host "Checking API health at $ApiUrl/health ..."
$health = Invoke-RestMethod -Uri "$ApiUrl/health"
if ($health.status -ne "ok") { throw "API status is $($health.status)" }
if ($health.checks.api -ne "ok") { throw "API check failed" }
if ($health.checks.mysql -ne "ok") { throw "MySQL check failed" }
if ($health.checks.redis -ne "ok") { throw "Redis check failed" }

Write-Host "Checking web at $WebUrl ..."
$web = Invoke-WebRequest -Uri $WebUrl -UseBasicParsing
if ($web.Content -notmatch "SOHOZ") { throw "Web page missing SOHOZ brand" }

Write-Host "Smoke OK"
