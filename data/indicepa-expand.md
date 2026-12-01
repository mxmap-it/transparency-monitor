# indicepa-expand — enti che dovrebbero stare in IndicePA

Stazioni appaltanti presenti nel registro ANAC (dati L. 190/2012) ma assenti da IndicePA. Per ciascuna il dataset
dice se, secondo il criterio del metodo `indicepa-expand-extension-0.4`, dovrebbe essere iscritta in IndicePA e
perché, oppure perché no. Pagina pubblica con elenco ricercabile:
https://visibilita.51-158-36-151.sslip.io/public/indicepa-expand/

Classificazione **proposta**, in attesa della validazione giuridica: non è un accertamento di violazione.

## Dati

Run [`runs/indicepa-expand-extension-2026-11/`](runs/indicepa-expand-extension-2026-11/):

| file | contenuto |
|---|---|
| `extension.csv` | enti inclusi (dovrebbero stare in IndicePA), con motivo, livello e basi normative |
| `not-included.csv` | organizzazioni non incluse, con il motivo |
| `extension.json` | entrambi gli elenchi, conteggi, etichette italiane dei codici |
| `manifest.json` | sha256 di ogni file e dei database di ingresso, comando di generazione, commit del codice |
| `README.md` | conteggi, colonne, sha256 |

Solo organizzazioni: le persone fisiche sono escluse; nessuna PEC, email o nome di persona.

## Criterio (in breve)

Inclusi, in quest'ordine di prova:

1. **controllo pubblico** dal censimento MEF delle partecipazioni 2023 (tipo di controllo dichiarato o quote
   dirette pubbliche oltre il 50%, quotate escluse): d.lgs. 33/2013 art. 2-bis c.2 lett. b; per le società,
   iscrizione in IPA ai sensi dell'art. 2 c.2 lett. c del CAD. Livello «confermato» se il sito dell'ente
   conferma il controllo pubblico, altrimenti «misurato»;
2. **amministrazione pubblica per categoria** (enti pubblici non economici, amministrazioni pubbliche, comuni,
   unioni di comuni, scuole, enti ospedalieri): d.lgs. 33/2013 art. 2-bis c.1, art. 1 c.2 d.lgs. 165/2001,
   iscrizione in IPA obbligatoria (art. 6-ter e art. 2 c.2 lett. a CAD). Inferenza dalla categoria: «candidato»;
3. **ente pubblico economico**: d.lgs. 33/2013 art. 2-bis c.2 lett. a; base dell'iscrizione in IPA da verificare.

Prima di ogni altro criterio (dalla versione 0.2): le **articolazioni di enti già in IPA** non sono enti a sé.
Reparti delle Forze armate, comandi dei Carabinieri, Questure, Prefetture, comandi dei Vigili del fuoco, uffici
giudiziari, soprintendenze… fanno gare con un codice fiscale proprio, ma gli obblighi di trasparenza e
l'iscrizione in IPA sono dell'ente di cui fanno parte. Escono con il motivo `office_of_ipa_entity` («articolazione
di un ente già in IPA») e l'ente nelle colonne `parent_ipa_code`, `parent_cf`, `parent_name`. Fonte: il dataset
IndicePA [«Unità organizzative che ricevono fatture elettroniche»](https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche)
(SFE: codice fiscale dell'ufficio ed ente IPA di appartenenza; `office_match = ipa_sfe`, livello «misurato»), più
poche eccezioni riviste a mano per i codici fiscali che SFE non conosce (`office_match = override`, livello
«candidato»; elenco con i motivi in `visibilita_pa/registry/office_overrides.csv`).

Non inclusi: articolazioni di enti già in IPA, società quotate, partecipazioni pubbliche di minoranza (art. 2-bis
c.3), soggetti di diritto privato senza prova di controllo pubblico, natura giuridica non determinabile, enti
cessati, enti già in IPA.

Dalla versione 0.3 l'**autonomia prevale**: un ufficio con sito istituzionale e sezione «Amministrazione
trasparente» propri, o che per legge dovrebbe averli (musei e istituti del Ministero della cultura con autonomia
speciale, Agenzia Industrie Difesa, Guardia costiera, Vigili del fuoco, commissari straordinari con sito proprio…),
è un ente a sé e segue i criteri normali. Le colonne `autonomy` e `autonomy_basis` dicono l'ente collegato e la base.

### Versioni

- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): un ente autonomo per corpo (Guardia
  costiera, Vigili del fuoco); Esercito, Marina e Aeronautica autonomi dal Ministero della Difesa; le loro unità
  escono con il motivo `office_of_autonomous_entity` («articolazione di un ente autonomo»); gli uffici con sito e
  sezione AT propri sono enti autonomi. Effetto: inclusi 2.790 → 2.747, non inclusi 4.142 → 4.185
  (`office_of_ipa_entity` 1.729, `office_of_autonomous_entity` 421).
  Rigenerato il 1/12 con l'elenco MiC verificato sul DPCM 57/2024 art. 24 e i reparti incerti assegnati: inclusi
  2.768, non inclusi 4.164 (`office_of_ipa_entity` 1.704, `office_of_autonomous_entity` 423).
- `indicepa-expand-extension-0.3` (1/12/2026, decisione di Fabio): enti autonomi collegati classificati come ogni
  altro ente; colonne `autonomy`, `autonomy_basis`. Effetto: inclusi 2.677 → 2.790, non inclusi 4.255 → 4.142
  (`office_of_ipa_entity` 2.231 → 2.094); 137 enti autonomi tornano alla classificazione normale, 113 inclusi.
- `indicepa-expand-extension-0.2` (1/12/2026, decisione di Fabio): nuovo motivo `office_of_ipa_entity`, prima di
  ogni altro; colonne `parent_ipa_code`, `parent_cf`, `parent_name`, `office_match`; la mappa delle articolazioni è
  un ingresso del manifest. Effetto sul run di novembre: inclusi da 4.376 a 2.677, non inclusi da 2.556 a 4.255,
  di cui 2.231 articolazioni (Giustizia 954, Difesa 382, Cultura 281, Interno 138, Infrastrutture 137, Polizia di
  Stato 69, Carabinieri 39…).
- `indicepa-expand-extension-0.1` (1/12/2026): prima versione.

Il metodo completo è in `METODO.md` del repository del codice, sezione «Estensione di IndicePA».

## Come riprodurre

Il codice è in questo stesso repository (`mxmap-it/transparency-monitor`), un livello sopra `data/`.

1. Fare il checkout del commit indicato in `manifest.json` (`code.commit`).
2. Mettere i tre file di ingresso ai percorsi elencati in `manifest.json` (`generation.inputs`) e controllarne
   lo sha256:
   - `lavoro/indicepa-expand/expand.sqlite` (anagrafe ricostruita degli enti fuori IPA);
   - `lavoro/at-map/cross-pvl-2026-11.sqlite` (mappa delle sezioni AT dai link PVL);
   - `lavoro/ipa/office-map-2026-12-01.csv` (articolazioni di enti IPA), che si rigenera con
     `.venv/bin/python tools/build_office_map.py` dal dataset SFE di IndicePA del 1/12/2026 (sha256 in
     `office-map-2026-12-01.json`) e dal dump IPA «enti» dell'11/11/2026.
3. Eseguire, dalla radice del repository del codice:

   ```
   .venv/bin/python tools/indicepa_expand/export_extension.py
   ```

   oppure, per scrivere altrove: `--out <cartella>` (e `--db`, `--at-db`, `--office-map` per altri percorsi
   degli ingressi).
4. Confrontare gli sha256 dei file prodotti con quelli di `manifest.json`: con gli stessi ingressi coincidono,
   perché i file non contengono la data di esecuzione (`generated` è l'ultima osservazione del database).

## Licenza

CC BY 4.0 — citare «Transparency Monitor».
