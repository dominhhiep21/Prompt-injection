# Giữ máy không tự ngủ trong lúc còn thực nghiệm đang chạy (run_eval.py hoặc queue_after_direct.sh).
# Không sửa cài đặt nguồn; màn hình vẫn tắt bình thường. Tự thoát khi không còn tiến trình nào.
# Dừng tay: tắt cửa sổ/tiến trình powershell chạy script này.
Add-Type -Namespace W -Name P -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
$ES = [uint32]'0x80000001'  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
[W.P]::SetThreadExecutionState($ES) | Out-Null
"giữ thức từ $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
while ($true) {
    $busy = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='bash.exe' OR Name='sleep.exe'" |
        Where-Object { $_.CommandLine -match 'run_eval\.py|run_rag_eval\.py|queue_after_direct\.sh' }
    if (-not $busy) { break }
    [W.P]::SetThreadExecutionState($ES) | Out-Null
    Start-Sleep -Seconds 60
}
[W.P]::SetThreadExecutionState([uint32]'0x80000000') | Out-Null
"hết thực nghiệm, thôi giữ thức lúc $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
