# Visibilità PA

Misura se i siti della pubblica amministrazione italiana sono **accessibili e indicizzabili** da motori di ricerca
e bot, a partire dalle sezioni «Amministrazione trasparente» (art. 9 c. 1 d.lgs. 33/2013: vietati «filtri e altre
soluzioni tecniche» che impediscano l'indicizzazione). Specifica: [`SPECIFICA.md`](SPECIFICA.md) (bozza 0.3).
Stato e punto di ripresa: [`STATE.md`](STATE.md). Diagnosi della beta: [`DIAGNOSI-BETA.md`](DIAGNOSI-BETA.md).

Repository **privato** finché Fabio Pietrosanti non decide altrimenti. Codice: EUPL-1.2 ([`LICENSE`](LICENSE));
dati pubblicati: CC BY 4.0 ([`LICENSE-DATI`](LICENSE-DATI)). **Nessun dato pesante qui**: archivio, stato e open
data stanno in `archivio/`, `lavoro/`, `pubblica/` (ignorati da git) e andranno in un repository dati separato (da decidere).

## Struttura (specifica §8)

```
visibilita_pa/
  nucleo/
    comune.py            percorsi, User-Agent dichiarati, archivio content-addressed (sha256), stato SQLite, ritmo per host
    sonde/sonda.py       sonda HTTP della beta 1.1.0 (requests), firme WAF, noindex
    sonde/estesa.py      verifica estesa della beta (identità, origini, caratterizzazione)
    sonde/verifica.py    1.2.0: DNS (sistema + resolver pubblici), TCP v4/v6, TLS (SNI, SECLEVEL), curl -v, Playwright, Chrome reale (undetected-chromedriver)
    sonde/misura.py      1.2.0: misura completa di un ente (home, sezione AT, robots, identità, browser)
    sonde/trova.py       1.2.0: link alla sezione (testo, alt/title/aria, rimandi, DOM renderizzato), ricerca interna, confronto delle vie
    diagnosi/esito.py    1.2.0: classificazione pura e deterministica di una misura
    diagnosi/tassonomia.py, piattaforme.py   tassonomia dei blocchi e piattaforme (beta)
    export/esporta.py    open data della beta (schema in export/schema/)
    fonti/it.py          registro ANAC L.190, IndicePA, anagrafica ANAC, CIG di test
  profili/
    robots/robots.py     parser robots.txt RFC 9309 (profilo R1)
    at/giro.py           1.2.0: giro del monitor AT (misura, conferma a 60 min, esporta)
    at/censimento.py     CLI della beta 1.1.0 (tutti i comandi di allora)
    at/pec.py            PEC preparate (mai inviate dal codice) e registro invii
strumenti/diagnosi_beta.py   campione, rimisura e confronto con la beta
scripts/giro.sh              UN SOLO COMANDO per il giro (da clone pulito), ripartibile
scripts/sorvegliante.sh      ripresa automatica da cron
tests/                       test senza rete (fixture) e di invarianza
```

## Uso

```sh
git clone <repo> visibilita-pa && cd visibilita-pa
ELENCO=lavoro/pilota/enti.json scripts/giro.sh 2026-11-pilota   # pilota su un elenco di enti
scripts/giro.sh 2026-11                                          # giro completo (~30.700 enti): solo con il via di Fabio
.venv/bin/python -m pytest -q tests                              # test senza rete
```

`giro.sh` crea la `.venv` dalle dipendenze bloccate (`requirements.lock`), installa Chromium di Playwright nella cache
dell'utente, gira con `nice`, memoria limitata (`systemd-run --user`, `MEMORIA=8G`) e `xvfb-run` per il Chrome con
finestra. Stato in `lavoro/trasparenza/stato.sqlite`; rilanciarlo riprende; se è in corso o finito esce subito.
Ripresa automatica: `*/30 * * * * <clone>/scripts/sorvegliante.sh <RUN> [<elenco>]`.

Requisiti sul server: Python ≥ 3.11, `curl`, `xvfb-run`, Google Chrome installato (per la via «browser normale»).
chromedriver si scarica da solo nella cartella dell'utente (nessun sudo).

## Regole (AGENTS.md §3 di analisi-spesa-ict, eccezione «Amministrazione trasparente»)

Solo sezioni AT e atti obbligatori; ≥ 5 s fra due richieste allo stesso host e un filo per **indirizzo IP**;
mai CAPTCHA risolti, mai rotazione di IP o proxy, mai login; User-Agent dichiarati con l'URL del progetto
(`visibilita-pa/1.2 (+URL)` per il bot; UA del Chrome installato + ` visibilita-pa (+URL)` per il browser e anche
per il Chrome reale pilotato da undetected-chromedriver). Mai impersonare Googlebot, Bingbot o crawler AI.
Nessuna PEC o comunicazione a terzi parte dal codice.

## Corrispondenza con analisi-spesa-ict

Il nucleo viene da `analisi-spesa-ict/tools/trasparenza/` al commit `778c8d31` (1.1.0-beta, 4/11/2026). Il modulo
originale resta intatto e funzionante finché Fabio non decide lo split.

| analisi-spesa-ict `tools/trasparenza/` | visibilita-pa |
|---|---|
| `comune.py` | `visibilita_pa/nucleo/comune.py` (UA nuovi; quelli della beta restano come `UA_BOT_BETA`, `UA_BROWSER_BETA`) |
| `sonda.py` | `visibilita_pa/nucleo/sonde/sonda.py` |
| `diagnosi.py` | `visibilita_pa/nucleo/sonde/estesa.py` |
| `tassonomia.py`, `piattaforme.py` | `visibilita_pa/nucleo/diagnosi/` |
| `esporta.py`, `schema/` | `visibilita_pa/nucleo/export/` (cartella pubblica di default: `pubblica/`) |
| `fonti.py` | `visibilita_pa/nucleo/fonti/it.py` |
| `robots.py` | `visibilita_pa/profili/robots/robots.py` |
| `censimento.py`, `pec.py` | `visibilita_pa/profili/at/` |
| `test_trasparenza.py` | `tests/test_trasparenza.py` |
| `giro.sh` | `scripts/giro-beta.sh` (storico); il giro nuovo è `scripts/giro.sh` |
| `README.md`, `METODO.md` | `docs/README-beta-1.1.0.md`, `METODO.md` (1.2.0) |
| `progetti/visibilita-pa/SPECIFICA.md` | `SPECIFICA.md` (0.3, con §12 sul repository) |
| `lavoro/trasparenza/stato.sqlite` (server) | non copiato; istantanea in sola lettura in `~/visibilita-pa/lavoro/beta/` sul server per la diagnosi |
| open data `sito/static/dati/trasparenza/` | `pubblica/` (non versionato; repository dati da decidere) |

Variabili d'ambiente invariate (`TRASPARENZA_RADICE`, `ARCHIVIO_ROOT`, `TRASPARENZA_DB`, …) più `VISIBILITA_PAGINA`,
`VISIBILITA_CHROME`, `VISIBILITA_PUBBLICA`, `VISIBILITA_TETTO`.
