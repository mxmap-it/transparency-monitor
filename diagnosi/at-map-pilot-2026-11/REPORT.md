# Pilota AT (A5) — confronto beta ↔ metodo at-map-0.1 sui 223 enti (6/11/2026)

Run `pilot-2026-11` con `map.py build --ladder` (scala di client sui respinti), 223 enti della beta,
9 min 26 s con `--parallel 8` (~2,5 s/ente di orologio, ~20 s/ente seriali). Confronto con la beta:
`outcome.classifica` (1.3.0) ricalcolato sulle misure in `lavoro/diagnosi-beta/misure/`.

## Numeri del pilota

201 sezioni su 223 enti; accessibilità: 126 raggiungibili, 37 timeout, 13 WAF, 10 TLS invalido, 7 DNS,
4+4 HTTP 5xx/404. Googlebot: 112 indicizzabili, 48 irraggiungibili, 12 robots della sezione, 10 TLS,
8 `blocked_waf_ip` (candidati per la coda residenziale), 7 noindex. Anomalie: **65 `anac_l190_stale`**
(29% degli enti: l'URL comunicato ad ANAC non porta a una sezione viva), 9 `multiple_sections`.

## Incrocio per ente (classi principali)

| n | beta (1.3.0) | nuovo (at-map-0.1) | lettura |
|---|---|---|---|
| 59 | accessibile | ok_indexable | concordi |
| 8+6+2+2+4 | tls / noindex / robots / WAF / negato-a-tutti | stesso esito nuovo | concordi |
| 24+21 | irraggiungibile | no_section_found / timeout | in parte enti morti davvero, in parte misure singole senza regola dei 3 giorni (il pilota è one-shot) |
| 16 | irraggiungibile | ok_indexable | **correzione**: la beta ripiegava sull'host del file L.190 (fornitori), il nuovo scopre la sezione dalla home |
| 10 | bloccato da robots.txt | ok_indexable | **correzione**: la beta valutava il robots sul percorso del **documento** L.190 (es. `Disallow: /sdg/`, `/portals/…/SiscomArchivio/`), non sulla sezione; la catena at-map valuta home e sezione |
| 11 | accessibile | no_section_found | enti senza home viva né `at_url_anac` nell'input del pilota: la beta aveva trovato la sezione per altre vie (es. host L.190); da recuperare con `cross-pvl` e con l'input completo del censimento |
| 4 | url non valido | ok_indexable | discovery migliorata |

## Costi misurati

~20 s/ente seriali (4-6 richieste + scala sui respinti). Proiezione 30.700 enti: ~170 ore seriali;
con la struttura per gruppi di IP e parallel 64-128 → **1-2 giorni** di giro, dominato dagli hoster
AT condivisi (ritmo 5 s per IP).

## Verdetto aggregato (regola di Fabio, 6/11 sera — at-map-0.2)

**Una sezione viva non indicizzabile dai motori = violazione.** Applicata al pilota: 87 `compliant_art9`,
**23 `violation_art9`** (sezioni bloccate elencate una per una con ruolo e via di scoperta), 50
`no_live_section`, 63 `no_section_found`. Ruoli: 120 `primary` (dal sito istituzionale), 81 `secondary`.
Numeri **provvisori**: misure singole, senza conferme ≥60 min / 3 giorni, e uso interno fino a R2.5.

## Punti aperti per Fabio (gate A5)

1. I 37 timeout del pilota sono misure singole: nel giro vero passano dalla regola dei 3 giorni
   (A4/scanner) prima di diventare KO.
2. Gli 8 `blocked_waf_ip` candidati aspettano la coda residenziale (A6) per distinguere blocco
   datacenter da blocco per tutti.
3. `internal_search` non è scattata nel pilota (il fallback parte solo con home viva senza link AT):
   casistica da osservare sul giro largo.
