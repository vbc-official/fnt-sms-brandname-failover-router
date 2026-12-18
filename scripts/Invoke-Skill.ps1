<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-sms-brandname-failover-router.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-sms-brandname-failover-router'
)

$ErrorActionPreference = 'Stop'
$SkillId = '421'
$SkillSlug = 'fnt-sms-brandname-failover-router'
$RepoUrl = 'https://github.com/vbc-official/fnt-sms-brandname-failover-router.git'

$RequiredInputs = @(
    @{ Field = 'Cấu hình các kênh gửi OTP'; Detail = 'Thứ tự ưu tiên (ví dụ: 1. Zalo ZNS, 2. SMS Brandname chính, 3. SMS Brandname dự phòng / Voice OTP).' },
    @{ Field = 'Thông tin kết nối nhà cung cấp'; Detail = 'Credentials của Zalo ZNS và ít nhất 1-2 cổng SMS Brandname (eSMS, SpeedSMS, Viettel, VNPT, Stringee).' },
    @{ Field = 'Chính sách chống spam (Rate Limit)'; Detail = 'Khoảng cách tối thiểu giữa 2 lần gửi lại (cooldown 60s), giới hạn tối đa/giờ/SĐT (ví dụ 5 lần) và tối đa/ngày/IP.' },
    @{ Field = 'Cơ chế lưu mã OTP an toàn'; Detail = 'Redis lưu hash của OTP (SHA-256/HMAC) kèm `attempts_left` và `expires_at`, không lưu OTP dạng plaintext.' }
)
$Checklist = @(
    'OtpService với CSPRNG, lưu hash trong Redis và giới hạn 5 lần nhập sai.',
    'MultiChannelOtpRouter hỗ trợ định tuyến ZNS -> SMS Brandname -> Voice OTP với Circuit Breaker.',
    'Middleware Rate Limiter đa tầng (SĐT, IP, Cooldown 60s).',
    'Bảng log `otp_dispatch_logs` theo dõi tỷ lệ thành công và chi phí theo từng kênh.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
