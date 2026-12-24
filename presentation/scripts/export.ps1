$ErrorActionPreference="Stop"
$root=Split-Path $PSScriptRoot
$app=New-Object -ComObject PowerPoint.Application
$deck=$app.Presentations.Open("$root\SageCare-Soutenance.pptx",-1,0,0)
try {
$deck.SaveAs("$root\SageCare-Soutenance.pdf",32)
foreach($page in $deck.Slides){
 foreach($shape in $page.Shapes){
 if($shape.HasTextFrame -and $shape.TextFrame.HasText){
 $rng=$shape.TextFrame.TextRange
 if($rng.BoundHeight -gt $shape.Height+3 -or $rng.BoundWidth -gt $shape.Width+3){Write-Output "$($page.SlideIndex) $($rng.Text) $($rng.BoundHeight) / $($shape.Height)"}
 }
 }
}
}finally{$deck.Close()}
