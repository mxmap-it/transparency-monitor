# Tunnel residenziale: installazione su un PC di casa

Il server esce dall'IP di casa attraverso un tunnel SSH inverso aperto dal PC (`tools/residential/tunnel.ps1`):
sul server diventa un proxy SOCKS5 su `127.0.0.1:1080`. Sul PC non si apre nessuna porta e non serve il repo.

## Requisiti del PC
- Windows sempre acceso, con l'utente collegato (accesso automatico o sessione lasciata aperta), alimentazione di rete.
- Client OpenSSH (di serie su Windows 10/11).

## Installazione (una volta)
1. Copiare sul PC `tools/residential/tunnel.ps1` e `tools/residential/install-tunnel.ps1` nella stessa cartella
   (senza password: https://visibilita.51-158-36-151.sslip.io/public/setup/tunnel.ps1 e .../public/setup/install-tunnel.ps1).
2. In PowerShell: `powershell -ExecutionPolicy Bypass -File install-tunnel.ps1`.
3. Mandare a Claude la riga della chiave pubblica che lo script stampa: Claude la aggiunge a
   `~mxmap.it/.ssh/authorized_keys` limitata al solo port forwarding (`restrict,port-forwarding,permitlisten="127.0.0.1:1080"`).
4. Collegarsi una volta a mano (`ssh mxmap.it@51.158.36.151`) per accettare la chiave dell'host, poi riavviare.

## Verifica
Nell'hub la scheda «Tunnel residenziale» mostra l'IP di uscita. Log sul PC: `%LOCALAPPDATA%\visibilita-pa-tunnel.log`.

## Se il PC si spegne
Nessun danno: la controprova residenziale si ferma senza registrare esiti e il watchdog del server (ogni 30 minuti)
la fa ripartire da dove era quando il tunnel torna. Una sessione SSH morta libera la porta in circa 90 secondi.
Un solo PC per volta: se due PC aprono il tunnel, il secondo viene rifiutato (porta occupata) e riprova ogni 15 s.
