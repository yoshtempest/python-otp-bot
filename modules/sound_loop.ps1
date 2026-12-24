param(
    [Parameter(Mandatory = $true)]
    [string]$Path,
    [double]$Volume = 1.0
)

Add-Type -AssemblyName PresentationCore

$player = New-Object System.Windows.Media.MediaPlayer
$player.Volume = [Math]::Max(0.0, [Math]::Min(1.0, $Volume))
$player.Open([uri]$Path)

$deadline = [DateTime]::UtcNow.AddSeconds(5)
while (-not $player.NaturalDuration.HasTimeSpan -and [DateTime]::UtcNow -lt $deadline) {
    Start-Sleep -Milliseconds 50
}
if (-not $player.NaturalDuration.HasTimeSpan) {
    exit 1
}

$duration = $player.NaturalDuration.TimeSpan
$cycle = [Math]::Max($duration.TotalSeconds, 0.1)
$startedAt = [DateTime]::UtcNow
$player.Play()

# Loop playback until the bot terminates this process. A wall-clock cycle is
# used because MediaPlayer may reset Position to zero at the end of the file.
while ($true) {
    if (([DateTime]::UtcNow - $startedAt).TotalSeconds -ge $cycle) {
        $player.Position = [TimeSpan]::Zero
        $player.Play()
        $startedAt = [DateTime]::UtcNow
    }
    Start-Sleep -Milliseconds 100
}
