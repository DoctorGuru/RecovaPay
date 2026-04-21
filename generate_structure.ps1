param (
    [string]$Root = ".",
    [string]$OutputFile = "project_structure.txt"
)

$ExcludeDirs = @(
    "venv",
    ".venv",
    ".git",
    "__pycache__",
    "node_modules",
    "migrations",
    "staticfiles",
    ".idea",
    ".vscode"
)

# Clear output file if it exists
if (Test-Path $OutputFile) {
    Remove-Item $OutputFile
}

function Write-Line {
    param ([string]$Text)
    Add-Content -Path $OutputFile -Value $Text
}

function Print-Tree {
    param (
        [string]$Path,
        [string]$Prefix = ""
    )

    $items = Get-ChildItem -LiteralPath $Path -Force |
        Where-Object {
            if ($_.PSIsContainer) {
                $ExcludeDirs -notcontains $_.Name
            } else {
                $true
            }
        } |
        Sort-Object { -not $_.PSIsContainer }, Name

    for ($i = 0; $i -lt $items.Count; $i++) {
        $item = $items[$i]
        $isLast = ($i -eq $items.Count - 1)

        $branch = if ($isLast) { "\\-- " } else { "|-- " }
        Write-Line "$Prefix$branch$($item.Name)"

        if ($item.PSIsContainer) {
            $newPrefix = if ($isLast) { "$Prefix    " } else { "$Prefix|   " }
            Print-Tree -Path $item.FullName -Prefix $newPrefix
        }
    }
}

Write-Line "Project Structure"
Write-Line "================="
Print-Tree -Path (Resolve-Path $Root)

Write-Output "Structure exported to $OutputFile"
