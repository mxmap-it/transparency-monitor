# Indicizzazione effettiva: prima verifica (6/11/2026, da residenziale via browser)

Metodo «indicizzazione effettiva» (METODO at-map, punto 3 della sezione «Chi altro è bloccato?»):
interrogazione `site:` negli indici dei motori, da browser come un utente qualunque, poche query.

## trasparenza-pa.net (hoster AT di migliaia di enti; robots: Googlebot ammesso, `*` e Bingbot negati)

- **Google** `site:trasparenza-pa.net`: **molti risultati** (sezioni AT di scuole e comuni indicizzate
  con titoli e snippet) → Googlebot passa, come il robots dichiara.
- **DuckDuckGo (indice Bing)** `site:trasparenza-pa.net`: **1 solo risultato**, senza contenuto, con lo
  snippet «We would like to show you a description here but the site won't allow us» (URL noto ma
  contenuto non scaricabile per robots) → il blocco a `*`/Bingbot è EFFICACE: l'hoster è di fatto
  invisibile su Bing/DDG.
- Bing diretto dal pannello: l'operatore `site:` non è stato onorato (risultati fuori tema) — per Bing
  usare DuckDuckGo o una sessione con mercato impostato.

## Controllo positivo: trasparenza.aci.it (verdetto indexable)

- DuckDuckGo: indicizzata con titolo «Amministrazione trasparente - ACI» e snippet completo → coerente.

## Lettura

Il cerchio dichiarato → agito → effetto si chiude sul caso sistemico del pilota: il robots di
trasparenza-pa.net produce **differenza reale di visibilità fra motori** (visibile su Google, invisibile
su Bing). Per il metodo: il verdetto `blocked_robots_section` per `tutti (*)`/Bingbot su questo hoster ha
ora anche la prova d'effetto; resta la conferma ≥ 60 min del robots prima d'ogni uso esterno (e R2.5).
Le query `site:` entrano nelle sedute «con calma» come l'ai_fetch: poche per volta, registrate.
