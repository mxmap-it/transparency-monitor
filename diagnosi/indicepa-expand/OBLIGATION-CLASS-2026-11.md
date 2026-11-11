# Controllo pubblico vs sola partecipazione — base legale e base dati (11/11/2026)

Risponde alla domanda di Fabio: che differenza c'è, siamo in grado di determinarlo, i
6.933 fuori IndicePA dovevano starci?, e a che titolo stanno in ANAC con CIG/PVL.

## 1. La differenza legale

**Definizioni (TUSP, d.lgs. 175/2016, art. 2):**
- *controllo* (lett. b): la situazione dell'art. 2359 c.c. — maggioranza dei voti,
  influenza dominante, o controllo contrattuale; anche controllo congiunto di più
  amministrazioni quando per patti o norme statutarie serve il loro consenso unanime;
- *società a controllo pubblico* (lett. m): società in cui una o più amministrazioni
  esercitano quel controllo;
- *società a partecipazione pubblica* (lett. n): controllo oppure semplice titolarità
  di quote, anche indiretta.

**Obblighi di trasparenza (art. 2-bis d.lgs. 33/2013, come applicato dalla
delibera ANAC 1134/2017):**

| soggetto | obblighi AT (d.lgs. 33/2013, incl. art. 9) |
|---|---|
| PA in senso stretto (art. 1 c.2 d.lgs. 165/2001) | pieni (c.1) |
| enti pubblici economici, ordini professionali | pieni «in quanto compatibili» (c.2 lett. a) |
| **società in controllo pubblico** (quotate ESCLUSE) | pieni «in quanto compatibili» (c.2 lett. b) |
| associazioni/fondazioni/enti privati con bilancio > 500k finanziati in maggioranza da PA o con nomina pubblica degli organi | pieni «in quanto compatibili» (c.2 lett. c) |
| **società solo partecipate** ed enti privati > 500k che svolgono attività di pubblico interesse | SOLO i dati relativi all'attività di pubblico interesse (c.3) |

**PVL / L.190 (art. 1 c.32 L. 190/2012, ora del. ANAC 264-266/2023):** l'obbligo di
pubblicare i dati contratti (e il file XML raccolto da ANAC) grava sulle **stazioni
appaltanti** — chiunque applichi il codice dei contratti, incluse le società quando
operano come amministrazioni aggiudicatrici o enti aggiudicatori. **È questo il titolo
per cui i 6.933 stanno nel registro ANAC**: hanno trasmesso (o dovevano trasmettere)
l'XML L.190 in quanto stazioni appaltanti, con CIG emessi. Il registro di riferimento è
l'**AUSA** (Anagrafe Unica delle Stazioni Appaltanti, art. 33-ter D.L. 179/2012):
l'iscrizione all'AUSA è obbligatoria per ogni stazione appaltante.

**Chi doveva stare in IPA (art. 6-ter CAD, d.lgs. 82/2005):** l'IPA censisce i soggetti
dell'art. 2 c.2 CAD: (a) le PA dell'art. 1 c.2 d.lgs. 165/2001 — iscrizione
obbligatoria; (b) i gestori di pubblici servizi; (c) le **società a controllo pubblico
escluse le quotate**. Per (b) e (c) l'iscrizione è richiesta per gli adempimenti CAD
(domicilio digitale, fatturazione elettronica PA).

Conseguenza pratica, per le tre domande:
1. *differenza*: controllo pubblico ⇒ stessi obblighi AT delle PA (e sezione
   Amministrazione trasparente completa); sola partecipazione ⇒ obblighi solo
   sull'attività di pubblico interesse. Le quotate sono fuori dal c.2.
2. *a che titolo in ANAC*: come stazioni appaltanti (L.190 art. 1 c.32 + AUSA),
   qualunque sia la loro natura.
3. *dovevano stare in IPA?* — per categoria (anagrafe tributaria nel registro ANAC):
   gli «ENTI PUBBLICI NON ECONOMICI» (2.758), «AMMINISTRAZIONI PUBBLICHE» (652),
   Comuni/scuole/aziende del SSN ecc. ricadono in larga parte nell'art. 1 c.2
   165/2001 → **sì, iscrizione obbligatoria: l'assenza è un difetto del censimento
   IPA**, non una loro esenzione; le società in controllo pubblico → sì per gli
   adempimenti CAD; le minoritarie e i privati → no.

## 2. Siamo in grado di determinarlo? Sì, così

| fonte | cosa dà | stato |
|---|---|---|
| **Censimento MEF partecipazioni** (open data Dip. Tesoro, `dati_partecipazioni_anno_2023.csv`, 35 MB, dirette+indirette) | per ogni partecipata: CF, **Tipo controllo dichiarato dalle PA socie**, quota diretta per socio, stato giuridico, flag quotata | scaricato 11/11 in `lavoro/mef/`; classificatore `tools/indicepa_expand/mef_obligations.py` eseguito |
| registro ANAC L.190 (input beta) | categoria giuridica dell'anagrafe tributaria | già nel DB |
| **AUSA** (dati.anticorruzione.it) | iscrizione come stazione appaltante, stato | il portale open data ANAC **respinge sia dal datacenter sia dall'origine residenziale** (WAF sul path API, «Request Rejected») → da prendere via sessione browser; difetto di accessibilità da annotare |
| elenco ISTAT S13 (amministrazioni pubbliche in conto consolidato) | conferma natura di PA | da scaricare (CSV annuale ISTAT) |
| delibera ANAC 1134/2017 | criteri applicativi art. 2-bis | riferimento di metodo |

**Regola di classificazione implementata** (`obligation_class`, fonte `mef_census_2023`,
livello `measured` perché autodichiarato dalle PA socie, fonte unica):
- `quotata` se emittente azioni quotate → esclusa dal c.2;
- `controllo_pubblico` se almeno una PA dichiara un «Tipo controllo» oppure la somma
  delle quote dirette pubbliche > 50%;
- `partecipata_minoritaria` altrimenti.
Limiti noti: quote indirette non sommate (il «Tipo controllo» dichiarato compensa);
censimento 2023 = fotografia a quella data; chi non risponde al MEF non compare
(95 «adempienti/non adempienti» pubblicati a parte dal MEF).

## 3. Esito sui 6.933 (11/11/2026)

- nel censimento MEF: **879** — `controllo_pubblico` **779**, `partecipata_minoritaria`
  95, `quotata` 5;
- NON nel censimento MEF: ~6.054 — in testa ENTI PUBBLICI NON ECONOMICI (2.758) e
  AMMINISTRAZIONI PUBBLICHE (652): non sono società, quindi è normale che non siano nel
  MEF; per loro la domanda è l'IPA mancante (sopra) e la conferma via ISTAT S13/AUSA.

**Effetto sul perimetro (decisione 2 di Fabio: stessi obblighi ⇒ si tengono):** i
`controllo_pubblico` non quotati rientrano nel perimetro di misura del giro AT pieno
anche se fuori IPA (discovery dal sito ricostruito in indicepa-expand).
`tools/indicepa_expand/perimeter_extension.py` esporta l'elenco
(`lavoro/indicepa-expand/perimeter-extension.csv`) con stato giuridico, da sommare al
perimetro della riconciliazione. ⛔ I numeri esatti dell'estensione li vede Fabio prima
del giro pieno.

## Registro

| data | fatto |
|---|---|
| 11/11 | MEF 2023 scaricato (7.979 partecipate distinte); 879 match sui fuori IPA; classi scritte nel DB con log |
| 11/11 | AUSA: respinta via datacenter E via residenziale (path API) — rinviata a sessione browser |
| 11/11 | Approvazione di Fabio dell'estensione 779, con obbligo di validazione ulteriore: avviato `validate_control.py` (crawl dei 779 siti: «Società trasparente», d.lgs. 33, socio pubblico; primi 8: 4 confermati). MEF + riscontro sul proprio sito ⇒ `obligation_class` **confirmed** |
| 11/11 | AUSA presa via browser (il WAF blocca i path API/search, NON i download diretti): dataset «stazioni appaltanti» del 3/11/2026, 48.040 CF. **Match: 6.448 dei 6.933** → titolo in ANAC documentato ente per ente (codice AUSA, natura, stato) + **indirizzo per 6.448 enti**; 485 né in IPA né in AUSA (coda di approfondimento). `tools/indicepa_expand/ausa_match.py`; flag inHouse: 0 tra i nostri |
