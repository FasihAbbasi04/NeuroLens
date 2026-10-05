# Adds slide transitions and automatic build animations to the deck (pptxgenjs cannot write them).
# Objects are grouped by the index at the end of their objectName (goal-card0, goal-h0, goal-t0 -> group 0);
# unnumbered icons join the group of the card drawn just before them. Each group fades in after the previous one,
# so a slide builds itself in 2-4 seconds with no clicks. Charts wipe up, phones fly in.
param([string]$Deck = "$PSScriptRoot\NeuroLens_FYP2_Mid.pptx")

$msoAnimEffectFade = 10; $msoAnimEffectWipe = 22; $msoAnimEffectFly = 2
$triggerWith = 2; $triggerAfter = 3
$ppEffectFadeSmoothly = 3849

$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open($Deck, $false, $false, $false)
foreach ($s in $p.Slides) {
    $s.SlideShowTransition.EntryEffect = $ppEffectFadeSmoothly
    $s.SlideShowTransition.Duration = 0.6
    # clear any previous animations so the script can be re-run
    while ($s.TimeLine.MainSequence.Count -gt 0) { $s.TimeLine.MainSequence.Item(1).Delete() }
    $group = $null; $last = $null; $first = $true
    foreach ($sh in $s.Shapes) {
        if ($sh.Type -eq 14) { continue }                      # placeholders (titles) appear with the slide
        $name = $sh.Name
        if ($name -match '(\d+)$') { $g = $Matches[1] } elseif ($name -like 'icon*') { $g = $group } else { $g = $name }
        $effect = $msoAnimEffectFade
        if ($sh.HasChart) { $effect = $msoAnimEffectWipe }
        elseif ($name -like 'phone*' -or $name -like 'app-phone*') { $effect = $msoAnimEffectFly }
        $trigger = if ($first -or $g -ne $group) { $triggerAfter } else { $triggerWith }
        $e = $s.TimeLine.MainSequence.AddEffect($sh, $effect, 0, $trigger)
        $e.Timing.Duration = if ($sh.HasChart) { 0.8 } elseif ($effect -eq $msoAnimEffectFly) { 0.6 } else { 0.4 }
        if ($trigger -eq $triggerAfter -and -not $first) { $e.Timing.TriggerDelayTime = 0.05 }
        $group = $g; $first = $false
    }
}
$p.Save()
$count = $p.Slides.Count
$p.Close(); $pp.Quit()
"animated $count slides"
