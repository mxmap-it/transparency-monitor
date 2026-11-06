# Revisione degli enti senza sezione AT trovata (pilota 223, 6/11/2026)

Premessa di Fabio: tutte le PA dovrebbero avere la sezione AT in home, ANAC le controlla a mano.
Quindi ogni «non trovata» è prima di tutto un sospetto di errore nostro, e solo dopo le verifiche
un'anomalia dell'ente. Percorso: 63 `no_section_found` → re-run col **browser vero su ogni home**
(JS+CSS, certificati ignorati e registrati) → **10 recuperati subito** (8 TLS invalidi, 1 WAF superato,
1 rate-limit: il link c'era, serviva il browser) → giro di apprendimento sui 53 restanti, caso per caso
→ fix generici → secondo re-run: **altri 2 recuperati** (consulentidellavoro.im.it col fix dell'ancora a
sola immagine; icpicentia col gemello `.edu.it`, che atterra su trasparenza-pa.net). Totale: **12 falsi
negativi nostri corretti su 63; ne restano 51**, classificati sotto.

## Che cosa ha imparato il sistema (fix generici già applicati)

1. **Browser su ogni home senza link AT**, anche non raggiungibile da curl; la resa è **prova**
   (`home_rendered`: titolo, byte, occorrenze di «trasparen», titolo di blocco) anche quando non trova.
2. **Ancore con sola immagine**: `<a href="…"><img src="…/amministrazione-trasparente.png"></a>` senza
   testo né alt — il nome file dell'immagine ora entra nel punteggio (caso consulentidellavoro.im.it,
   che guadagna il link alla prossima misura).
3. **URL L.190 senza schema** (`trasparenza-pa.net/…`): `https://` anteposto.
4. **Scuole `.gov.it` morte in DNS**: ritentativo automatico sul gemello `.edu.it` (migrazione 2018-19;
   nel campione: iovinoscotellaro, unionecso, ics-santorso, deamicisnapoli hanno il file L.190 proprio
   sul dominio `.edu.it`).

## I 53, classificati (dettaglio tabellare in fondo)

**A. Input senza sito istituzionale (14)** — la lista beta non ha `sito_ipa`; tutti hanno però l'URL del
file L.190 (host spesso di fornitori: giustizia.it, authorityonline, alperia…). Fix generico proposto:
completare la home dal censimento IndicePA corrente prima del giro pieno; mai dedurre la home dall'host
del file L.190 (regola della beta confermata).

**B. Dominio morto in DNS (13, dopo il recupero .edu.it)** — enti soppressi/accorpati o domini cambiati
(ordini professionali, case di riposo, unioni di comuni). Da riconciliare col censimento IPA aggiornato;
per te: conferma se soppressi.

**C. Home viva ma zero «trasparen» nel DOM renderizzato (10)** — **i casi da guardare a mano**:

| cf | home | titolo reso | lettura mia |
|---|---|---|---|
| 01081300210 | sudpla.it | Südpla S.r.l. | partecipata, nessun link «Società trasparente»: possibile violazione vera |
| 03120341205 | veloceindustry.it | Veloce Industry | come sopra |
| 04599340967 | trusttechnologies.it | **«The URL you requested has been blocked»** | blocco anche al browser dal datacenter → coda residenziale |
| 02798850273 | www.aulss3.veneto.it | **«Regione Veneto»** (segnaposto, un solo link) | al datacenter arriva una pagina parcheggiata; il sito vero esiste → coda residenziale |
| 80003510254 | www.clz.bl.it | **«Regione Veneto»** (stesso segnaposto) | stesso pattern: hosting regionale veneto che parcheggia i domini verso di noi |
| 93007980894 | arcidiocesi.siracusa.it | Chiesa di Siracusa | curia vescovile nel registro ANAC: è tenuta all'AT? anomalia di perimetro |
| 91020550769 | marateawelcome.it | sito turistico | `sito_ipa` sbagliato nel censimento: è il portale turistico, non il comune |
| 01752750784 | albocampana.asmenet.it/…sez=22 | Albo pretorio | `sito_ipa` punta all'albo, non alla home |
| 07063880962 | leretispa.it | Le Reti | partecipata; il L.190 è su /area-fornitori/adempimenti-legge-190: sezione atipica |
| 80006620084 | consulentidellavoro.im.it | Ordine CdL Imperia | **errore nostro, corretto e verificato**: link a sola immagine (fix 2), ora trovato |

**D. Timeout anche col browser (7)** — comuni piccoli e un consiglio nazionale: rete o blocco datacenter
silenzioso; regola dei 3 giorni + coda residenziale.

**E. TLS non recuperato (4)** — fra cui regione.molise.it (connessione chiusa) e scuolaalfieri (503
dietro certificato): rete + 3 giorni.

**F. Challenge «Visitor anti-robot validation» anche al browser (2)** — dallachiesaspinelli.edu.it,
fmsantacecilia.it: la challenge non si completa in 4 s headless; coda residenziale.

**G. 5xx (1)** — aspenna.it, connessione chiusa.

## Conseguenze per il sistema

- Generiche già applicate: le 4 sopra. Proposta ulteriore: attesa challenge più lunga (8-10 s) per i
  casi F prima della coda residenziale.
- Specifiche per ente: nessuna per ora — i casi C sono o violazioni candidate o input sbagliati, non
  richiedono codice ad hoc.
- Perimetro: il caso arcidiocesi va deciso (dentro o fuori l'universo AT?).
- La **coda residenziale (A6)** è il prossimo collo di bottiglia: C(2)+D(7)+F(2)+trust = ~12 casi del
  pilota la aspettano già.

La tabella completa dei 53 (cf, home, esito, titolo reso, occorrenze, errore browser) è in
`lavoro/at-map/pilot-review-rows.json` sul server e nei dati del run `pilot-nosec-r2`.
