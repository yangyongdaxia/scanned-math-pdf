param(
  [Parameter(Mandatory = $true)][string]$Pdf,
  [Parameter(Mandatory = $true)][string]$OutDir,
  [string]$Spec,
  [string]$Pages,
  [int]$MaxTokens = 32768,
  [int]$Dpi = 220,
  [switch]$SkipOverflow
)

$ErrorActionPreference = 'Stop'
$Skill = Split-Path -Parent $PSScriptRoot
$PagesDir = Join-Path $OutDir 'pages'
New-Item -ItemType Directory -Force -Path $PagesDir | Out-Null

Write-Host "[1/4] Render PDF"
$renderArgs = @((Join-Path $Skill 'scripts\render_pdf.py'), $Pdf, $PagesDir, '--dpi', $Dpi)
if ($Pages) { $renderArgs += @('--pages', $Pages) }
python @renderArgs

Write-Host "[2/4] Transcribe pages"
$transArgs = @((Join-Path $Skill 'scripts\transcribe_pages.py'), $PagesDir, $PagesDir, '--max-tokens', $MaxTokens)
if ($Pages) { $transArgs += @('--pages', $Pages) }
python @transArgs

if (-not $Spec) {
  Write-Host "No spec supplied. Pages are ready in $PagesDir; write spec.json then run assemble_md.py."
  exit 0
}

$Note = Join-Path $OutDir 'note.md'
Write-Host "[3/4] Assemble Markdown"
python (Join-Path $Skill 'scripts\assemble_md.py') $PagesDir $Spec $Note

Write-Host "[4/4] Validate"
node (Join-Path $Skill 'scripts\validate_katex.mjs') $Note
if (-not $SkipOverflow) {
  node (Join-Path $Skill 'scripts\measure_overflow.mjs') $Note --widths 600,560
}

Write-Host "Done: $Note"
