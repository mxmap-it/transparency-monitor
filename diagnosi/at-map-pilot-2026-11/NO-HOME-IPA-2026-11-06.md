# Enti senza home: riscontro sul censimento IPA (6/11/2026)

I 14 enti del pilota senza `home_url` né `at_url_anac` (REPORT.md, riga «11 + 3 analoghi») sono stati
cercati nel dataset IPA «enti» (datastore CKAN, risorsa `d09adf99-dc10-4349-8c53-27b1e5aa97b6`),
per `Codice_fiscale_ente` e in full-text, una richiesta ogni 5 s.

## Esito

- **13 su 14 NON esistono più nell'IPA di oggi**: `91003730925, 10381250017, 80009530405,
  95220960637, 80001390576, 81001560119, 01594270207, 02413180213, 80014360038, 03287480820,
  03881450401, 05135710480, 80015350368`. Presenti nell'input (derivato da ANAC L.190) ma assenti
  dal censimento corrente: con ogni probabilità enti **cessati, soppressi o accorpati**.
- **1 su 14 esiste ma senza sito**: `83004140188` — «Consorzio Intercomunale per Un Piano di
  Sviluppo Alta Lomellina», `Sito_istituzionale` nullo.

## Conseguenze sul metodo

1. Nuovi difetti in tassonomia (METODO, tabella difformità):
   - `anac_l190_entity_not_in_ipa`: l'elenco ANAC L.190 contiene un ente che l'IPA non censisce più
     → non è un ente da misurare ma un difetto del registro da segnalare (PEC ad-hoc, dopo R2.5);
     mai conteggiarlo come violazione art. 9.
   - `ipa_site_missing`: ente vivo nell'IPA senza `Sito_istituzionale` → la discovery parte solo da
     cross-pvl/at_url_anac; se una sezione viva emerge, il difetto resta da notificare all'ente.
2. Per il giro pieno: la riconciliazione input ↔ IPA va fatta PRIMA della misura (join sul CF),
   così i cessati escono dal perimetro con causa registrata invece di finire in `no_section_found`.
3. I 13 CF qui sopra escono dal perimetro del pilota con causa `anac_l190_entity_not_in_ipa`
   (provvisoria fino alla validazione R2.5); il consorzio resta dentro via cross-pvl.
