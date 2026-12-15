# serve.ps1 - 停車位管理系統的本機網頁伺服器
# 用法：把此檔與 parking-osm.html 放在同一資料夾，右鍵「用 PowerShell 執行」，或雙擊 start.bat
# 參數：.\serve.ps1 -Port 8000 -Page parking-osm.html -NoBrowser
param(
    [int]$Port = 8000,
    [string]$Page = "parking-osm.html",
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$Root = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$Root = [System.IO.Path]::GetFullPath($Root)

$Mime = @{
    ".html" = "text/html; charset=utf-8"; ".htm" = "text/html; charset=utf-8"
    ".js"   = "application/javascript; charset=utf-8"; ".css" = "text/css; charset=utf-8"
    ".json" = "application/json; charset=utf-8"; ".csv" = "text/csv; charset=utf-8"
    ".txt"  = "text/plain; charset=utf-8"; ".svg" = "image/svg+xml"
    ".png"  = "image/png"; ".jpg" = "image/jpeg"; ".jpeg" = "image/jpeg"
    ".gif"  = "image/gif"; ".webp" = "image/webp"; ".ico" = "image/x-icon"
    ".woff" = "font/woff"; ".woff2" = "font/woff2"
}

# 找一個可用的連接埠（若 8000 被佔用就往上找）
$listener = $null
for ($p = $Port; $p -lt $Port + 20; $p++) {
    $try = New-Object System.Net.HttpListener
    $try.Prefixes.Add("http://localhost:$p/")
    try { $try.Start(); $listener = $try; $Port = $p; break }
    catch { $try.Close() }
}
if (-not $listener) { Write-Host "找不到可用的連接埠 ($Port - $($Port+19))" -ForegroundColor Red; Read-Host "按 Enter 結束"; exit 1 }

$url = "http://localhost:$Port/$Page"
Write-Host ""
Write-Host "  停車位管理系統伺服器已啟動" -ForegroundColor Green
Write-Host "  網址：$url" -ForegroundColor Cyan
Write-Host "  資料夾：$Root"
Write-Host "  關閉此視窗或按 Ctrl+C 停止伺服器"
Write-Host ""
if (-not $Page -or -not (Test-Path -LiteralPath (Join-Path $Root $Page))) {
    Write-Host "  注意：找不到 $Page，請確認它與 serve.ps1 在同一資料夾。" -ForegroundColor Yellow
}
if (-not $NoBrowser) { Start-Process $url }

try {
    while ($listener.IsListening) {
        $task = $listener.GetContextAsync()
        while (-not $task.AsyncWaitHandle.WaitOne(500)) { }   # 讓 Ctrl+C 可以中斷
        $ctx = $task.GetAwaiter().GetResult()
        $req = $ctx.Request; $res = $ctx.Response
        try {
            $rel = [System.Uri]::UnescapeDataString($req.Url.AbsolutePath.TrimStart('/'))
            if ([string]::IsNullOrEmpty($rel)) { $rel = $Page }
            $full = [System.IO.Path]::GetFullPath((Join-Path $Root $rel))
            $status = 200
            if (-not ($full + "\").StartsWith($Root.TrimEnd("\") + "\", [System.StringComparison]::OrdinalIgnoreCase)) {
                $status = 403
            } elseif (Test-Path -LiteralPath $full -PathType Container) {
                $full = Join-Path $full "index.html"
            }
            if ($status -eq 200 -and (Test-Path -LiteralPath $full -PathType Leaf)) {
                $bytes = [System.IO.File]::ReadAllBytes($full)
                $ext = [System.IO.Path]::GetExtension($full).ToLower()
                $res.ContentType = if ($Mime[$ext]) { $Mime[$ext] } else { "application/octet-stream" }
                $res.Headers.Add("Cache-Control", "no-cache")
                $res.ContentLength64 = $bytes.Length
                if ($req.HttpMethod -ne "HEAD") { $res.OutputStream.Write($bytes, 0, $bytes.Length) }
            } else {
                if ($status -eq 200) { $status = 404 }
                $msg = [System.Text.Encoding]::UTF8.GetBytes("$status")
                $res.StatusCode = $status
                $res.ContentType = "text/plain; charset=utf-8"
                $res.OutputStream.Write($msg, 0, $msg.Length)
            }
            Write-Host ("{0:HH:mm:ss}  {1}  {2}  /{3}" -f (Get-Date), $res.StatusCode, $req.HttpMethod, $rel)
        } catch {
            Write-Host "錯誤：$($_.Exception.Message)" -ForegroundColor Red
        } finally {
            try { $res.OutputStream.Close() } catch { }
        }
    }
} finally {
    $listener.Stop(); $listener.Close()
    Write-Host "伺服器已停止。"
}
