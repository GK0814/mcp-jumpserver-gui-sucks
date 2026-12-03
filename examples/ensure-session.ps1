param(
    [Parameter(Mandatory = $true)]
    [string]$Username,

    [string]$CredentialKey = "mcp-jumpserver-gui-sucks",

    [string]$UvPath = "uv"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

& $UvPath run --directory $projectRoot mcp-jumpserver-gui-sucks refresh-session `
    --force `
    --login-if-expired `
    --credential-key $CredentialKey `
    --username $Username
exit $LASTEXITCODE
