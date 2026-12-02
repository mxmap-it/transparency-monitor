"""Riconciliazione con il dump IndicePA del 1/12/2026 (metodo indicepa-expand-extension-0.5.1, verifica dei dati).

L'universo di indicepa-expand è riconciliato con il dump IPA dell'11/11/2026. Le regole leggono anche il dump del
1/12/2026 (`ipa_enti_20261201`): un CF che lì è già `Codice_fiscale_ente` di un ente IPA si è iscritto dopo l'11/11 e
non va più proposto per l'iscrizione. Esce con `already_in_ipa`, l'ente IPA nelle colonne `parent_*` e il legame
`same_entity` (stesso ente, già in IndicePA). Livello `measured`: è un dato del dump ufficiale.
"""
from __future__ import annotations

from .common import OFFICE_REASONS, Ctx, Decision


def run(ctx: Ctx) -> list[Decision]:
    out = []
    for cf, r in ctx.run.items():
        x = ctx.ipa_cf_1201.get(cf)
        if not x or cf in ctx.ipa_cf_1111 or r["reason"] in OFFICE_REASONS or r["reason"] == "already_in_ipa":
            continue
        ev = (f"CF iscritto in IndicePA come ente {x['Codice_IPA']} «{x['Denominazione_ente'].strip()}» (categoria "
              f"{x['Codice_Categoria']}, aggiornamento {(x.get('Data_aggiornamento') or '')[:10] or 'n.d.'}) nel dump "
              f"del 1/12/2026; assente dal dump dell'11/11/2026 usato per la riconciliazione del run")
        out.append(Decision(cf, "ipa_registered_after_reconcile", "status", "already_in_ipa", x["Codice_IPA"], cf,
                            x["Denominazione_ente"].strip(), confidence="measured", evidence=ev))
    return out
