param(
    [Parameter(Mandatory = $true)]
    [string]$BaseUrl,

    [Parameter(Mandatory = $true)]
    [string]$Username,

    [string]$CredentialKey = "mcp-jumpserver-gui-sucks",

    [string]$UvPath = "uv"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Running the first interactive login. The password will be saved in Windows Credential Manager."
& $UvPath run --directory $projectRoot mcp-jumpserver-gui-sucks login `
    --base-url $BaseUrl `
    --username $Username `
    --credential-key $CredentialKey `
    --save-password
exit $LASTEXITCODE
