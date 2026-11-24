# Tunnel residenziale: installazione su un PC di casa

Dal 24/11 c'è **un solo tunnel**: il servizio comune del server (`/opt/residenziale/LEGGIMI.md`, utente ssh
`residenziale`, porta 127.0.0.1:1080, comando `via-casa stato`). Il vecchio `tools/residential/tunnel.ps1`
(utente mxmap.it) è dismesso: due tunnel sulla stessa porta si contendevano la 1080 e il lavoro si fermava.

## Installazione (PowerShell come amministratore)
```powershell
mkdir $env:USERPROFILE\casa -Force; cd $env:USERPROFILE\casa
$u = "https://visibilita.51-158-36-151.sslip.io/public/setup/casa"
foreach ($f in "installa.ps1","tunnel-casa.cmd","disinstalla.ps1") { Invoke-WebRequest "$u/$f" -OutFile $f }
powershell -ExecutionPolicy Bypass -File .\installa.ps1
```
Lo script disattiva il vecchio tunnel di visibilita-pa, registra l'attività «IP residenziale server» (parte
all'avvio di Windows anche senza login) e stampa la chiave pubblica, da mandare a Claude: va in
`/var/lib/residenziale/.ssh/authorized_keys` con `restrict,port-forwarding,permitlisten="127.0.0.1:1080"`.
Log sul PC: `%LOCALAPPDATA%\residenziale\tunnel.log`. Rimozione: `disinstalla.ps1`.

Un PC alla volta: due PC accesi con il tunnel si rubano la porta a vicenda.
