# Wasted Moments footage sync (runs on your PC).
# Reads requests/stream_links.txt from GitHub, downloads each new stream part with yt-dlp,
# uploads it to the GitHub release "footage" of the repo, then deletes the local copy.
# Claude's daily task takes the footage from there, cuts the clips and schedules them.
$ErrorActionPreference = "Continue"
$Repo = "5s44r7w6gd-prog/wasted-moments"
$Work = Join-Path $env:USERPROFILE "Downloads\WastedClips"
$Log  = Join-Path $Work "sync_log.txt"
New-Item -ItemType Directory -Force -Path $Work | Out-Null
function Say($m) { $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $m"; Write-Host $l; Add-Content -Path $Log -Value $l }

# only one copy at a time
$Lock = Join-Path $Work "sync.lock"
if ((Test-Path $Lock) -and ((Get-Item $Lock).LastWriteTime -gt (Get-Date).AddHours(-6))) { Say "Already running, exit."; exit }
Set-Content $Lock "running"
try {
  $links = gh api "repos/$Repo/contents/requests/stream_links.txt" -H "Accept: application/vnd.github.raw"
  if (-not $links) { Say "Could not read stream_links.txt from GitHub (check internet / gh auth login)."; exit }
  gh release view footage -R $Repo *> $null
  if ($LASTEXITCODE -ne 0) { gh release create footage -R $Repo --title "Stream footage" --notes "Stream parts for Wasted Moments Stream Clips. Uploaded automatically by wm_sync.ps1." | Out-Null }
  $have = @(gh release view footage -R $Repo --json assets --jq ".assets[].name")
  foreach ($line in ($links -split "`n")) {
    $line = $line.Trim()
    if ($line -eq "" -or $line.StartsWith("#")) { continue }
    $p = $line -split "\s+"
    if ($p.Count -lt 3) { Say "Skipping bad line: $line"; continue }
    $url = $p[0]; $start = $p[1]; $end = $p[2]
    $m = [regex]::Match($url, "(?:v=|live/|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})")
    if (-not $m.Success) { Say "No video id in: $url"; continue }
    $name = "part_$($m.Groups[1].Value)_$($start -replace ':','-')_$($end -replace ':','-').mp4"
    if ($have -contains $name) { continue }
    $file = Join-Path $Work $name
    if (-not (Test-Path $file)) {
      Say "Downloading $name"
      yt-dlp -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 --download-sections "*$start-$end" -o $file $url
      if (-not (Test-Path $file)) { Say "Download failed: $name"; continue }
    }
    Say "Uploading $name to GitHub"
    gh release upload footage $file -R $Repo --clobber
    if ($LASTEXITCODE -eq 0) { Remove-Item $file; Say "Done: $name" } else { Say "Upload failed (will retry next time): $name" }
  }
  Say "Sync finished."
} finally { Remove-Item $Lock -ErrorAction SilentlyContinue }
