<# : batch
@echo off
title OCI Group 수급 리포트 - 수동 실행
powershell -NoProfile -ExecutionPolicy Bypass -Command "$f='%~f0'; iex ((Get-Content -LiteralPath $f -Encoding UTF8) -join [char]10)"
echo.
pause
exit /b
#>
# ---------------------------------------------------------------
# OCI Group 수급 리포트 수동 실행 (더블클릭)
#  - 자동 실행이 안 됐을 때 GitHub에서 리포트 만들기를 직접 깨운다.
#  - 처음 한 번만 '실행 키'를 붙여넣으면 이 PC에 암호화해 저장한다.
#  - 별도 프로그램 설치 필요 없음 (Windows 기본 PowerShell만 사용)
# ---------------------------------------------------------------
$ErrorActionPreference = 'Stop'
$Repo     = 'oci-ir/oci-ir.github.io'
$Workflow = 'daily.yml'
$Page     = 'https://oci-ir.github.io/'
$Api      = "https://api.github.com/repos/$Repo"
$KeyDir   = Join-Path $env:APPDATA 'OCI_Report'
$KeyFile  = Join-Path $KeyDir 'key.dat'

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
try { [Net.WebRequest]::DefaultWebProxy.Credentials = [Net.CredentialCache]::DefaultNetworkCredentials } catch {}

function Say($t, $c = 'Gray') { Write-Host $t -ForegroundColor $c }
function Hdr($key) { @{ Authorization = "Bearer $key"; Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28'; 'User-Agent' = 'oci-report-runner' } }
function Plain($sec) { [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)) }
function Test-Key($key) {
    try { Invoke-RestMethod -Uri "$Api/actions/workflows/$Workflow" -Headers (Hdr $key) | Out-Null; $true } catch { $false }
}

Say ''
Say '  OCI Group 수급 리포트 - 수동 실행' 'Cyan'
Say '  ─────────────────────────────────' 'Cyan'
Say ''

# 1) 실행 키 불러오기 (없으면 처음 한 번 입력)
$key = $env:OCI_REPORT_KEY
if (-not $key -and (Test-Path $KeyFile)) {
    try { $key = Plain (Get-Content $KeyFile | ConvertTo-SecureString) } catch { $key = $null }
}
if ($key -and -not (Test-Key $key)) {
    Say '  저장된 실행 키가 만료됐거나 맞지 않습니다. 새 키를 입력해 주세요.' 'Yellow'
    $key = $null
}
while (-not $key) {
    Say '  [처음 한 번만] 담당자에게 받은 실행 키를 붙여넣고 Enter (화면에 표시되지 않음)' 'Yellow'
    $sec = Read-Host '  실행 키' -AsSecureString
    $try = (Plain $sec).Trim()
    if (-not $try) { return }
    if (Test-Key $try) {
        New-Item -ItemType Directory -Force $KeyDir | Out-Null
        ConvertTo-SecureString $try -AsPlainText -Force | ConvertFrom-SecureString | Set-Content $KeyFile
        $key = $try
        Say '  실행 키 저장 완료 (이 PC, 이 Windows 계정에서만 풀 수 있게 암호화)' 'Green'
    } else {
        Say '  키가 맞지 않습니다. 다시 확인해 주세요. (그냥 Enter = 종료)' 'Red'
    }
}
$H = Hdr $key

# 2) 기준일 정하기
$kst = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'Korea Standard Time')
Say ''
Say "  지금(한국시간) $($kst.ToString('yyyy-MM-dd HH:mm'))"
$d = (Read-Host '  기준일 YYYYMMDD 입력 (오늘이면 그냥 Enter)').Trim()
if ($d) {
    if ($d -notmatch '^\d{8}$') { Say '  날짜는 20261204처럼 숫자 8자리로 입력해 주세요.' 'Red'; return }
    $label = "$($d.Substring(0,4))-$($d.Substring(4,2))-$($d.Substring(6,2))"
} else {
    if ($kst.DayOfWeek -in 'Saturday', 'Sunday') { Say '  오늘은 주말입니다. 지난 날짜를 입력해 다시 실행해 주세요.' 'Yellow'; return }
    if ($kst.TimeOfDay -lt [TimeSpan]'15:41:00') { Say '  오늘 자료는 15:41 이후에 나옵니다. 그 뒤에 다시 실행해 주세요.' 'Yellow'; return }
    $label = "오늘($($kst.ToString('yyyy-MM-dd')))"
}

# 3) GitHub에 실행 요청
$since = [DateTime]::UtcNow.AddSeconds(-30)
$body = @{ ref = 'main'; inputs = @{ date = $d } } | ConvertTo-Json -Compress
try {
    Invoke-RestMethod -Method Post -Uri "$Api/actions/workflows/$Workflow/dispatches" -Headers $H -Body $body -ContentType 'application/json' | Out-Null
} catch {
    Say "  실행 요청 실패: $($_.Exception.Message)" 'Red'; return
}
Say ''
Say "  $label 리포트 만들기를 요청했습니다. 보통 1~2분 걸립니다." 'Green'
Say '  (KRX 자료가 아직 없으면 나올 때까지 기다렸다가 만듭니다. 창을 닫아도 계속 진행됩니다.)'
Say ''

# 4) 진행 상황 지켜보기 (최대 30분)
$run = $null
$end = (Get-Date).AddMinutes(30)
$last = ''
while ((Get-Date) -lt $end) {
    Start-Sleep -Seconds 8
    try {
        if (-not $run) {
            $r = Invoke-RestMethod -Uri "$Api/actions/workflows/$Workflow/runs?event=workflow_dispatch&per_page=5" -Headers $H
            $run = $r.workflow_runs | Where-Object { ([DateTime]$_.created_at).ToUniversalTime() -ge $since } | Select-Object -Last 1
            if (-not $run) { continue }
        } else {
            $run = Invoke-RestMethod -Uri "$Api/actions/runs/$($run.id)" -Headers $H
        }
    } catch { continue }
    $st = switch ($run.status) { 'queued' { '대기 중' } 'in_progress' { '만드는 중' } 'completed' { '끝' } default { $run.status } }
    if ($st -ne $last) { Say "  [$((Get-Date).ToString('HH:mm:ss'))] $st"; $last = $st }
    if ($run.status -eq 'completed') {
        Say ''
        if ($run.conclusion -eq 'success') {
            Say '  완료! 리포트 페이지를 엽니다. (안 바뀌어 보이면 Ctrl+F5)' 'Green'
            Start-Process $Page
        } else {
            Say "  실패했습니다 ($($run.conclusion)). 담당자에게 알려 주세요." 'Red'
            Say "  기록: $($run.html_url)"
        }
        return
    }
}
Say '  30분이 지나도 끝나지 않았습니다. 잠시 뒤 페이지를 확인하거나 담당자에게 알려 주세요.' 'Yellow'
Say "  페이지: $Page"
