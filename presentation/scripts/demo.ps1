$env:DEMO_PASS="Sc!7"+[guid]::NewGuid().ToString("N")
$env:DATABASE_URL="postgresql+psycopg://postgres:$($env:DEMO_PASS)@127.0.0.1:55439/sc_slides"
$id=docker run --rm -d -p 127.0.0.1:55439:5432 -e "POSTGRES_PASSWORD=$env:DEMO_PASS" -e POSTGRES_DB=sc_slides postgres:16-alpine
if(!$id){throw "Docker"}
try{
Start-Sleep 3
$proc=Start-Process .venv/Scripts/python.exe -ArgumentList 'presentation/scripts/demo.py' -WindowStyle Hidden -PassThru -RedirectStandardError presentation/demo.log
Start-Sleep 7
if(!$proc.HasExited){python presentation/scripts/capture.py}
Get-Content presentation/demo.log -Tail 10
} finally {
if($proc -and !$proc.HasExited){Stop-Process -Id $proc.Id}
docker stop $id
}
