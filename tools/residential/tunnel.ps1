# Reverse SOCKS tunnel: the desktop opens it, the server gets a SOCKS5 on 127.0.0.1:1080 whose
# traffic (DNS included) exits from Fabio's residential line (decision of Fabio, 6/11 late evening).
# No port is exposed on the desktop; the loop reconnects on drop. Scheduled at logon.
$server = "mxmap.it@51.158.36.151"
$log = "C:\Users\admin\Claude\visibilita-pa\log\residential-tunnel.log"
while ($true) {
    Add-Content $log "$(Get-Date -Format o) connecting"
    & ssh -N -R 127.0.0.1:1080 `
        -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 `
        -o ConnectTimeout=20 -o BatchMode=yes $server 2>> $log
    Add-Content $log "$(Get-Date -Format o) ssh exited with $LASTEXITCODE"
    Start-Sleep -Seconds 15
}
