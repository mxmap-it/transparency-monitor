# Riconciliazione input ↔ IPA sul codice fiscale (11/11/2026, prima del giro pieno)

Prerequisito del giro AT completo (NO-HOME-IPA-2026-11-06, conseguenza 2). Strumento:
`tools/at/ipa_reconcile.py`; input l'universo della beta (30.701 CF da ANAC L.190 2015-2023);
censimento IPA: dump completo del dataset «enti» (risorsa `d09adf99-dc10-4349-8c53-27b1e5aa97b6`,
23.772 enti, scaricato 11/11, sha256 `41669c38a9cc02c79b2ee8d69f538257d25bb11631cd3b6b798dc75ff2b0fc19`).
Risultati per CF in `lavoro/at-map/ipa-reconcile-2026-11-11/{perimeter.csv,summary.json}` (sul server).

## Esito

| classe | CF | perimetro | nota |
|---|---:|---|---|
| `in_ipa` | 22.854 | dentro | vivi con sito; **34** con sito IPA diverso da quello della beta (`site_changed`) |
| `in_ipa_liquidation` | 74 | dentro, marcati | `Ente_in_liquidazione=S` (es. IACP Benevento/Isernia/Avellino, Autovie Venete) |
| `ipa_site_missing` | 842 | dentro | vivi senza `Sito_istituzionale`: discovery solo via cross-pvl/at_url_anac; difetto da notificare |
| `not_in_ipa_known` | 6.930 | fuori | già «non in IndicePA» nell'input della beta (società, cessati storici) |
| `not_in_ipa_new` | 1 | fuori | `80003350677` Istituto d'arte «F.A. Grue»: in IPA alla beta, sparito oggi |

Perimetro del giro pieno: **23.770 enti** (77% dell'input). Ogni uscita porta la causa
`anac_l190_entity_not_in_ipa` (difetto del registro, mai violazione art. 9).

## Casi notevoli

- **3 «riapparsi»**: `01482560412` AMI SpA, `03786281208` ART-ER, `04912390871` AMTS Catania —
  «non in IndicePA» alla beta, oggi censiti: l'IPA è mobile, la riconciliazione va rifatta a ogni run.
- **3 siti IPA malformati** (difetto di qualità del registro, lato AgID): `00284250800`
  «www://comune.serrata.it», `00547700658` «htt://www.comune.ottati.sa.it», `02394210682`
  «htpp://www.galpescaabruzzo.it». La discovery li normalizza, ma il difetto resta annotabile.
- I 13 cessati del pilota rientrano tutti nei `not_in_ipa_known` (coerenza col riscontro del 6/11).

## Scelte che restano a Fabio (⛔)

1. **I 6.931 fuori perimetro**: confermi che il giro pieno NON li misura (restano nel registro con
   causa, segnalabili ad ANAC dopo R2.5)? In alternativa: misurarne l'URL L.190 come «storico».
2. **Partecipate e società tra i «non in IndicePA»**: molte sono vive ma semplicemente non tenute
   all'IPA. Vanno distinte (es. con il registro ANAC società partecipate) o la causa unica basta
   per questo run?
3. **I 74 in liquidazione**: dentro il perimetro (proposta: sì, obbligo vigente finché l'ente esiste)?
4. **I 34 `site_changed`**: la discovery parte dal sito IPA corrente (proposta), o da entrambi?
5. Gli **842 senza sito** restano dentro con difetto `ipa_site_missing` (già deciso 6/11) — nessuna
   azione, solo conferma.
