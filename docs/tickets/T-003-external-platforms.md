# T-003 · Piattaforme esterne di trasparenza non trovate

- **Aperto:** 7/12/2026, da T-001 (classe 2: 3 dei 10 falsi negativi AT del pilota, più D2 del 5/12).

## Problema

Molti enti, soprattutto scuole e comuni piccoli, pubblicano la sezione su piattaforme esterne. Per esempio:
- `trasparenza-pa.net/?codcli=…`
- `<ente>.trasparenza-valutazione-merito.it`
- `trasparenza.partout.it/enti/<ente>`
- `trasparenzascuole.it`
- madisoft «Nuvola»

L'imbuto le trova solo se la home le collega e se risponde. Queste piattaforme spesso bloccano il datacenter
(partout: timeout dal server, 200 da casa). Inoltre, quando un altro candidato è già stato accettato come
`found_not_linked`, la piattaforma non viene riprovata da casa.

## Proposta

1. Indice delle piattaforme: per ciascuna, come si costruisce o si trova l'URL dell'ente (sottodominio, codice
   cliente, slug del nome), dai casi già trovati nella mappa (`at-home-2026-12`, cross-pvl).
2. Per gli enti negativi, costruire o cercare l'URL sulla piattaforma della loro categoria e validarlo.
3. I candidati su piattaforma respinti dal datacenter (timeout, WAF) vanno sempre in coda L5, anche se un altro
   candidato è stato accettato.

## Verifica

Poggio Torriana, Cinisi, Cesareo e Saint-Christophe devono risultare trovati.
