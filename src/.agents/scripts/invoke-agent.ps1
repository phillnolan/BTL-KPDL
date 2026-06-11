param(
  [string]$Provider,
  [string]$Model,
  [string]$PromptFile,
  [string]$Output,
  [string]$Description,
  [string]$Root = ".",
  [string[]]$InputFile = @(),
  [string]$Sandbox = "workspace-write",
  [string]$ApprovalPolicy = "never",
  [string]$CodexReasoningEffort = "",
  [string]$GeminiApprovalMode = "default",
  [switch]$AllowOverwrite,
  [switch]$SkipOutputValidation,
  [switch]$DryRun
)

$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = $utf8NoBom
[Console]::OutputEncoding = $utf8NoBom
[Console]::InputEncoding = $utf8NoBom

if ($DryRun) {
    Write-Host "[DryRun] Would invoke $Model with prompt from $PromptFile"
    Write-Host "[DryRun] Input files: $($InputFile -join ', ')"
    Write-Host "[DryRun] Output will be saved to $Output"
    return
}

# 1. Prepare the full prompt
$fullPrompt = Get-Content -LiteralPath $PromptFile -Raw -Encoding UTF8

foreach ($file in $InputFile) {
    if (Test-Path $file) {
        $content = Get-Content -LiteralPath $file -Raw -Encoding UTF8
        $fullPrompt += "`n`n--- FILE: $file ---`n$content`n--- END FILE ---`n"
    } else {
        Write-Warning "Input file not found: $file"
    }
}

# 2. Call gemini CLI
$tempPromptFile = [System.IO.Path]::GetTempFileName()
[System.IO.File]::WriteAllText($tempPromptFile, $fullPrompt, $utf8NoBom)

try {
    $approvalFlag = if ($GeminiApprovalMode -eq "yolo") { "--yolo" } else { "" }
    
    # We use stdin to pass the prompt to avoid command line length limits
    # We provide a non-empty string to -p to ensure headless mode
    $result = $fullPrompt | gemini -m $Model -p "Bắt đầu xử lý context từ stdin..." $approvalFlag --skip-trust
    
    if ($Output) {
        # Simple extraction of code blocks if the output is supposed to be HTML
        # In this project, agents are expected to output the full file content.
        # We assume the model output is the content to be saved.
        
        # If the output is HTML, check for doctype
        if ($Output.EndsWith(".html") -and -not $SkipOutputValidation) {
            if ($result -notmatch "<!doctype html>" -and $result -notmatch "<html>") {
                # Try to extract from code block if model wrapped it
                if ($result -match "(?s)<!doctype html>.*</html>") {
                    $result = $Matches[0]
                } elseif ($result -match "(?s)<html>.*</html>") {
                    $result = $Matches[0]
                }
            }
        }
        
        [System.IO.File]::WriteAllText((Join-Path $Root $Output), $result, $utf8NoBom)
        
        # 3. Update index.md
        $indexPath = Join-Path $Root "agents-output/index.md"
        if (Test-Path $indexPath) {
            $newEntry = "| $Output | Đã tạo | $Description |`n"
            [System.IO.File]::AppendAllText($indexPath, $newEntry, $utf8NoBom)
        }
    }
    
    Write-Host "Successfully invoked $Model and saved to $Output"
} finally {
    if (Test-Path $tempPromptFile) { Remove-Item $tempPromptFile }
}
