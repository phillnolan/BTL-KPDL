param(
  [Parameter(Mandatory = $true)][string]$PromptFile,
  [string]$Output = "",
  [string]$Description = "",
  [string]$Root = ".",
  [string[]]$InputFile = @(),
  [ValidateSet("read-only", "workspace-write", "danger-full-access")]
  [string]$Sandbox = "workspace-write",
  [ValidateSet("untrusted", "on-request", "never")]
  [string]$ApprovalPolicy = "never",
  [switch]$AllowOverwrite,
  [switch]$SkipOutputValidation,
  [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = $utf8NoBom
[Console]::OutputEncoding = $utf8NoBom
[Console]::InputEncoding = $utf8NoBom

function Resolve-AgentRoot {
  param([string]$Path)

  if ([System.IO.Path]::IsPathRooted($Path)) {
    return [System.IO.Path]::GetFullPath($Path)
  }

  return [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Path))
}

function Resolve-AgentPath {
  param(
    [string]$Path,
    [string]$RootPath
  )

  if ([System.IO.Path]::IsPathRooted($Path)) {
    return [System.IO.Path]::GetFullPath($Path)
  }

  $rootCandidate = Join-Path $RootPath $Path
  if (Test-Path -LiteralPath $rootCandidate) {
    return [System.IO.Path]::GetFullPath($rootCandidate)
  }

  return [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Path))
}

function Get-FullPrompt {
  param(
    [string]$PromptFilePath,
    [string[]]$InputFiles,
    [string]$RootPath
  )

  if (-not (Test-Path -LiteralPath $PromptFilePath)) {
    throw "Prompt file not found: $PromptFilePath"
  }

  $fullPrompt = [System.IO.File]::ReadAllText($PromptFilePath, [System.Text.Encoding]::UTF8)

  foreach ($file in $InputFiles) {
    $inputPath = Resolve-AgentPath -Path $file -RootPath $RootPath
    if (Test-Path -LiteralPath $inputPath) {
      $content = [System.IO.File]::ReadAllText($inputPath, [System.Text.Encoding]::UTF8)
      $fullPrompt += "`n`n--- FILE: $file ---`n$content`n--- END FILE ---`n"
    } else {
      Write-Warning "Input file not found: $file"
    }
  }

  return $fullPrompt
}

function Normalize-AgentResult {
  param(
    [string]$Result,
    [string]$OutputPath,
    [switch]$SkipValidation
  )

  $text = $Result.Trim()

  if ($OutputPath -and $OutputPath.EndsWith(".html", [System.StringComparison]::OrdinalIgnoreCase) -and -not $SkipValidation) {
    if ($text -match "(?is)<!doctype html>.*</html>") {
      $text = $Matches[0]
    } elseif ($text -match "(?is)<html[^>]*>.*</html>") {
      $text = $Matches[0]
    } else {
      throw "Model output did not contain a complete HTML document for $OutputPath"
    }
  }

  return $text
}

function Save-AgentOutput {
  param(
    [string]$Text,
    [string]$Output,
    [string]$Description,
    [string]$RootPath,
    [switch]$AllowOverwrite
  )

  if (-not $Output) {
    return
  }

  $outputPath = if ([System.IO.Path]::IsPathRooted($Output)) {
    [System.IO.Path]::GetFullPath($Output)
  } else {
    [System.IO.Path]::GetFullPath((Join-Path $RootPath $Output))
  }

  if ((Test-Path -LiteralPath $outputPath) -and -not $AllowOverwrite) {
    throw "Output already exists. Pass -AllowOverwrite to replace it: $outputPath"
  }

  $outputDir = Split-Path -Parent $outputPath
  if ($outputDir -and -not (Test-Path -LiteralPath $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
  }

  [System.IO.File]::WriteAllText($outputPath, $Text, $utf8NoBom)

  $indexPath = Join-Path $RootPath "agents-output/index.md"
  if (Test-Path -LiteralPath $indexPath) {
    $newEntry = "| $Output | Đã tạo | $Description |`n"
    [System.IO.File]::AppendAllText($indexPath, $newEntry, $utf8NoBom)
  }
}

$model = "gpt-5.5"
$rootPath = Resolve-AgentRoot -Path $Root
$promptPath = Resolve-AgentPath -Path $PromptFile -RootPath $rootPath
$fullPrompt = Get-FullPrompt -PromptFilePath $promptPath -InputFiles $InputFile -RootPath $rootPath

if ($DryRun) {
  Write-Host "[DryRun] Would invoke codex directly"
  Write-Host "[DryRun] Model: $model"
  Write-Host "[DryRun] Reasoning effort: xhigh"
  Write-Host "[DryRun] Sandbox: $Sandbox"
  Write-Host "[DryRun] Approval policy: $ApprovalPolicy"
  Write-Host "[DryRun] Prompt file: $promptPath"
  Write-Host "[DryRun] Input files: $($InputFile -join ', ')"
  Write-Host "[DryRun] Output: $Output"
  return
}

$tempOutput = [System.IO.Path]::GetTempFileName()

try {
  $codexArgs = @(
    "--ask-for-approval", $ApprovalPolicy,
    "exec",
    "--model", $model,
    "--sandbox", $Sandbox,
    "--cd", $rootPath,
    "--color", "never",
    "--output-last-message", $tempOutput,
    "-c", 'model_reasoning_effort="xhigh"',
    "-"
  )

  $stdoutLines = $fullPrompt | & codex @codexArgs
  if ($LASTEXITCODE -ne 0) {
    throw "codex exited with code $LASTEXITCODE for model $model"
  }

  if (Test-Path -LiteralPath $tempOutput) {
    $result = [System.IO.File]::ReadAllText($tempOutput, [System.Text.Encoding]::UTF8)
  } else {
    $result = ($stdoutLines -join [Environment]::NewLine)
  }

  $normalized = Normalize-AgentResult -Result $result -OutputPath $Output -SkipValidation:$SkipOutputValidation
  Save-AgentOutput -Text $normalized -Output $Output -Description $Description -RootPath $rootPath -AllowOverwrite:$AllowOverwrite

  Write-Host "Successfully invoked $model directly through codex"
} catch {
  throw "Direct codex invocation failed. Ensure the Codex CLI is installed, authenticated, and runnable from this shell. Original error: $($_.Exception.Message)"
} finally {
  if (Test-Path -LiteralPath $tempOutput) {
    Remove-Item -LiteralPath $tempOutput -Force
  }
}
