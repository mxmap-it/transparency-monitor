"""indicepa-expand, metodo 0.5: regole di sfoltimento (tools/indicepa_expand/pruning/) su ingressi sintetici, e
coerenza delle tabelle del registro (office_rules.csv, entity_status.csv). Le cartelle di prova stanno sotto
lavoro/ (regola del server: niente /tmp)."""
import csv
import io
import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "indicepa_expand"))
from pruning import ceased, defence, interior, justice_other, non_pa, rules, run, schools, sources  # noqa: E402
from pruning.common import Ctx, Decision, scrub  # noqa: E402
from visibilita_pa.registry import ipa_offices  # noqa: E402

REG = ROOT / "visibilita_pa" / "registry"


def row(cf, name, reason="public_administration_category", included="true", **kw):
    r = {"cf": cf, "name": name, "reason": reason, "included": included, "autonomy": "", "parent_ipa_code": "",
         "parent_cf": "", "category_source": "AMMINISTRAZIONI PUBBLICHE", "legal_status": "", "province": "",
         "at_section_url": "", "at_section_source": "", "region": ""}
    r.update(kw)
    return r


def ipa(code, cf, name, cat="C1", **kw):
    r = {"Codice_IPA": code, "Codice_fiscale_ente": cf, "Denominazione_ente": name, "Codice_Categoria": cat,
         "Codice_MIUR": "", "Codice_comune_ISTAT": "", "Codice_catastale_comune": "", "Sito_istituzionale": "",
         **{f"Mail{i}": "" for i in range(1, 6)}}
    r.update(kw)
    return r


@pytest.fixture
def tmp():
    d = ROOT / "lavoro" / "pytest-pruning" / uuid.uuid4().hex[:8]
    d.mkdir(parents=True)
    yield d
    shutil.rmtree(d, ignore_errors=True)
    try:
        d.parent.rmdir()
    except OSError:
        pass


def fake_ctx(tmp, runrows, l190=None, ausa=None, ipa_rows=None, **extra):
    ctx = Ctx(tmp, tmp)
    ipa_rows = ipa_rows or []
    ctx.__dict__.update(
        run={r["cf"]: r for r in runrows}, l190=l190 or {}, ausa_all=ausa or {}, ipa_1111=ipa_rows, ipa_1201=ipa_rows,
        ipa_cf_1111={}, ipa_cf_1201={}, ipa_code_1111={r["Codice_IPA"]: r for r in ipa_rows},
        ipa_code_1201={r["Codice_IPA"]: r for r in ipa_rows}, sfe=[], sfe_cfs={}, overrides={}, facts={},
        ou_interior=[], ou=[], ipa_history={}, mef={})
    ctx.__dict__.update(extra)
    return ctx


# --- famiglia interno ------------------------------------------------------------------------------------------

def test_interno_host_l190(tmp):
    runrows = [row("80000000001", "QUESTURA DI PROVA"), row("80000000002", "COMANDO PROVINCIALE VIGILI DEL FUOCO"),
               row("80000000003", "POLIZIA LOCALE DI PROVA"), row("80000000004", "CORPO VVF VOLONTARI", province="Trento"),
               row("80000000005", "COMANDO PROVINCIALE VVF", reason="office_of_ipa_entity", included="false")]
    l190 = {"80000000001": [{"url_l190": "https://questure.poliziadistato.it/x.xml", "denominazione": ""}],
            "80000000002": [{"url_l190": "http://www.vigilfuoco.it/trasparenza/PROVA_2016.xml", "denominazione": ""}],
            "80000000003": [{"url_l190": "https://www.poliziadistato.it/x.xml", "denominazione": ""}],
            "80000000004": [{"url_l190": "http://www.vigilfuoco.it/trasparenza/TRENTO_2016.xml", "denominazione": ""}],
            "80000000005": [{"url_l190": "http://www.vigilfuoco.it/trasparenza/PROVA_2016.xml", "denominazione": ""}]}
    ausa = {"80000000002": [{"provincia_nome": "PROVA", "citta_nome": "PROVA", "citta_codice": "099001",
                             "denominazione": "", "stato": "ATTIVO", "indirizzo_odonimo": ""}],
            "80000000004": [{"provincia_nome": "TRENTO", "citta_nome": "TRENTO", "citta_codice": "022205",
                             "denominazione": "", "stato": "ATTIVO", "indirizzo_odonimo": ""}]}
    ds = {d.cf: d for d in interior.run(fake_ctx(tmp, runrows, l190, ausa))}
    assert set(ds) == {"80000000001", "80000000002"}       # polizia locale, VVF trentini, già articolazioni: fuori
    q, v = ds["80000000001"], ds["80000000002"]
    assert (q.rule_id, q.reason, q.parent_ipa_code, q.parent_cf) == \
        ("police_l190_host", "office_of_ipa_entity", "XZR4RNHR", "80202230589")
    assert (v.rule_id, v.reason, v.parent_ipa_code, v.parent_cf, v.group) == \
        ("fire_brigade_l190_host", "office_of_autonomous_entity", "", "80219290584", interior.VVF_GROUP)
    assert "«PROVA» = luogo del comando: sì" in v.evidence and "@" not in q.evidence + v.evidence


# --- famiglia difesa -------------------------------------------------------------------------------------------

def test_difesa_host_l190(tmp):
    runrows = [row("80000000011", "185 REGGIMENTO"), row("80000000012", "QUARTIER GENERALE ITALIANO"),
               row("80000000013", "TELEPASS S.P.A.", included="false", reason="undetermined_category"),
               row("80000000014", "COMANDO LEGIONE CARABINIERI"),
               row("80000000015", "NAVE PROVA", reason="office_of_ipa_entity", included="false", parent_ipa_code="m_d")]
    l190 = {"80000000011": [{"url_l190": "https://www.eserctio.difesa.it/x/dataset.xml"}],
            "80000000012": [{"url_l190": "https://www.difesa.it/Amministrazionetrasparente/qualsiasi/x.xml"}],
            "80000000013": [{"url_l190": "https://www.esercito.difesa.it/x.xml"}],
            "80000000014": [{"url_l190": "https://www.carabinieri.it/x.xml"}],
            "80000000015": [{"url_l190": "https://www.marina.difesa.it/cincnav/x.xml"}]}
    ipa_rows = [ipa("m_d", "80234710582", "Ministero della Difesa"), ipa("cc", "80236190585", "Arma dei Carabinieri"),
                ipa("gdf", "80194230589", "Guardia di Finanza")]
    ds = {d.cf: d for d in defence.run(fake_ctx(tmp, runrows, l190, ipa_rows=ipa_rows))}
    assert set(ds) == {"80000000011", "80000000012", "80000000014", "80000000015"}   # Telepass: nome contraddice
    assert (ds["80000000011"].rule_id, ds["80000000011"].parent_cf) == ("armed_forces_l190_host", "97175430582")
    assert "refuso" not in ds["80000000011"].evidence    # la nota sul refuso vale solo per il CF verificato
    assert (ds["80000000012"].rule_id, ds["80000000012"].parent_ipa_code) == ("defence_joint_l190", "m_d")
    assert (ds["80000000014"].rule_id, ds["80000000014"].parent_ipa_code) == ("carabinieri_l190_host", "cc")
    assert (ds["80000000015"].rule_id, ds["80000000015"].parent_cf) == ("armed_forces_unit_at_ministry", "97447760584")


# --- famiglia giustizia e uffici statali -----------------------------------------------------------------------

def test_giustizia_uffici_e_camere(tmp):
    runrows = [row("80000000021", "ARCHIVIO NOTARILE DISTRETTUALE"),
               row("80000000022", "CENTRO PRIMA ACCOGLIENZA"), row("80000000023", "CENTRO PRIMA ACCOGLIENZA"),
               row("80000000024", "SCUOLA DI FORMAZIONE POLIZIA PENITENZIARIA"),
               row("80000000025", "CAMERA DI COMMERCIO DI PAVIA"),
               row("80000000026", "AZIENDA SPECIALE DELLA CAMERA DI COMMERCIO DI PROVA"),
               row("80000000027", "AUTORITA' PORTUALE DI GENOVA")]
    l190 = {"80000000022": [{"url_l190": "https://www.giustizia.it/x.xml"}],
            "80000000023": [{"url_l190": "https://www.comune.prova.it/x.xml"}]}
    ausa = {"80000000025": [{"provincia_codice": "IT-PV", "citta_codice": "018110", "citta_nome": "PAVIA",
                             "stato": "ATTIVO"}]}
    ipa_rows = [ipa("m_dg", "80184430587", "Ministero della Giustizia"), ipa("GY7G6Z8F", "02667710202", "CCIAA CMP"),
                ipa("aspmalo", "02443880998", "AdSP Mar Ligure occidentale")]
    ds = justice_other.run(fake_ctx(tmp, runrows, l190, ausa, ipa_rows))
    by = {d.cf: d for d in ds if d.kind != "flag"}
    assert {cf: d.rule_id for cf, d in by.items()} == {
        "80000000021": "justice_office", "80000000022": "justice_office", "80000000024": "justice_office",
        "80000000025": "chamber_of_commerce_merged", "80000000027": "port_authority_merged"}
    assert "80000000023" not in by                    # «prima accoglienza» senza file L.190 su giustizia.it
    assert (by["80000000025"].reason, by["80000000025"].parent_ipa_code) == ("merged_into_ipa_entity", "GY7G6Z8F")
    assert {d.cf for d in ds if d.flag == "chamber_special_company"} == {"80000000026"}


# --- famiglia non PA ---------------------------------------------------------------------------------------------

def mef_row(cf, **kw):
    r = {"Amministrazione Codice Fiscale": "80000000000", "Quota partecipazione diretta (%)": "100",
         "Tipo controllo": "controllo solitario", "Partecipata Forma Giuridica": "Società per azioni",
         "Emittente Strumenti Quotati": "NO", "Società controllata da una quotata": "NO",
         "Società controllata da una quotata dichiarata": "NO", "GAL": "NO", "Partecipata Codice Fiscale": cf}
    r.update(kw)
    return r


def test_non_pa(tmp):
    runrows = [row("00000000031", "QUOTATA SPA", reason="public_control_mef"),
               row("00826040156", "SEA", reason="public_control_mef"),
               row("00000000032", "FONDAZIONE PROVA", reason="public_control_mef", category_source="FONDAZIONI"),
               row("05804521002", "SACE", reason="public_control_mef"),
               row("80013000478", "COLLEGIO IPASVI")]
    mef = {"00000000031": [mef_row("00000000031", **{"Emittente Strumenti Quotati": "SI"})],
           "00826040156": [mef_row("00826040156", **{"Emittente Strumenti Quotati": "SI"})],
           "00000000032": [mef_row("00000000032", **{"Partecipata Forma Giuridica": "Fondazione"})],
           "05804521002": [mef_row("05804521002", **{"Emittente Strumenti Quotati": "SI"})]}
    ipa_rows = [ipa("ciifp", "94270640488", "OPI interprovinciale Firenze Pistoia", "C14")]
    ds = {d.cf: d for d in non_pa.run(fake_ctx(tmp, runrows, ipa_rows=ipa_rows, mef=mef))}
    assert (ds["00000000031"].reason, ds["00000000031"].rule_id) == ("listed_company", "listed_instruments")
    assert (ds["00826040156"].kind, ds["00826040156"].flag) == ("flag", "listed_public_service_review")
    assert ds["00000000032"].reason == "private_law_body"
    assert "05804521002" not in ds                 # nell'elenco ISTAT S13: resta
    assert (ds["80013000478"].reason, ds["80013000478"].parent_ipa_code) == ("merged_into_ipa_entity", "ciifp")


# --- scuole: funzioni ----------------------------------------------------------------------------------------------

def test_scuole_funzioni():
    assert schools.geo_check("119", "111") == "compatible_province"          # province sarde (verificatore)
    assert schools.geo_check("015", "108") == "compatible_province" and schools.geo_check("001", "002") == "mismatch"
    assert schools.name_type("ISTITUTO COMPRENSIVO STATALE") == {"IC"}
    assert schools.name_type("2 CIRCOLO DIDATTICO") == {"EE"}
    assert schools.mim_host("​www.icprova.edu.it/pagina") == "icprova.edu.it"   # caratteri invisibili tolti
    assert schools.STATE_SCHOOL.search("IC VICO EQUENSE 3 A. SCARLATTI") and \
        not schools.NOT_STATE.search("IC VICO EQUENSE 3 A. SCARLATTI")                 # «SCARL» a parola intera
    assert schools.STATE_SCHOOL.search("POLO ARTISTICO STATALE DI LATINA")
    assert schools.ordinal("68 CIRCOLO DIDATTICO NAPOLI") == 68
    # 0.5.1 (verifica dei dati): numero romano in fondo ai nomi MIM delle direzioni didattiche
    assert schools.ordinal("NOCERA INFERIORE IV", trailing=True) == 4 and schools.ordinal("NOCERA INFERIORE IV") is None
    assert schools.ordinal("D.D. PARTINICO I - LA FATA", trailing=True) == 1
    assert schools.ordinal("CIRCOLO GIOVANNI XXIII", trailing=True) is None             # papa, non numero d'ordine
    # abbreviazioni dei nomi di scuola e «AZIENDA» solo a parola intera
    for n in ("ISTIT.TEC.STATALE PERITI AZIENDALI", "IPSSS \"E. DE AMICIS\"", "S.S.S. 1 GRADO 'GIOVANNI XXIII'"):
        assert schools.STATE_SCHOOL.search(n) and not schools.NOT_STATE.search(n), n
    assert schools.NOT_STATE.search("AZIENDA SPECIALE SCOLASTICA")
    # ambiti territoriali senza preposizione, non gli ambiti ottimali o sociali
    assert schools.USR.search("UFFICIO II AMBITO TERRITORIALE POTENZA")
    assert schools.USR.search("UFFICIO XI AMBITO TERRITORIALE MONZA BRIANZA")
    for n in ("AMBITO TERRITORIALE OTTIMALE 3", "AMBITO TERRITORIALE SOCIALE N. 4", "AMBITO TERRITORIALE DI CACCIA"):
        assert not schools.USR.search(n), n


def test_scuole_successore_e_convitto(tmp):
    ctx = fake_ctx(tmp, [], ipa_rows=[ipa("istsc_aaic000002", "90000000002", "IC Nuovo", "L33",
                                          Codice_MIUR="AAIC000002"),
                                      ipa("istsc_aavc010000", "90000000003", "Convitto", "L33",
                                          Codice_MIUR="AAVC010000")])
    mim = schools.Mim.__new__(schools.Mim)
    plessi = [("201516", "AAIC000001", "AAEE000011", "A001", "ROMA 1", "P1"),
              ("201516", "AAIC000001", "AAEE000012", "A001", "ROMA 2", "P2"),
              ("202627", "AAIC000002", "AAEE000011", "A001", "ROMA 1", "P1"),
              ("202627", "AAIC000002", "AAEE000012", "A001", "ROMA 2", "P2"),
              ("202627", "AAPC000003", "AAPC000003", "A001", "CORSO 3", "Liceo"),
              ("202627", "AAVC010000", "AAVC010000", "A001", "CORSO 4", "Convitto")]
    mim.ist = {(p[0], p[1]): {"name": p[5], "hosts": set(), "comuni": {p[3]}, "omni": set(), "annexed": False}
               for p in plessi}
    mim.ist[("202627", "AAPC000003")].update(annexed=True, comune_sede="A001")
    mim.plessi = plessi
    mim.years = sorted({p[0] for p in plessi})
    from collections import defaultdict
    mim.by_ist, mim.by_addr, mim.by_school, mim.codes_years = (defaultdict(list), defaultdict(set), defaultdict(set),
                                                               defaultdict(list))
    for p in plessi:
        mim.by_ist[(p[0], p[1])].append(p)
        mim.by_addr[(p[0], p[3], p[4])].add(p[1])
        mim.by_school[(p[0], p[2])].add(p[1])
    for (y, c) in mim.ist:
        mim.codes_years[c].append(y)
    fw, st = mim.forward("AAIC000001")
    assert st.startswith("ceased_in_mim_after_201516") and fw[0][0] == "AAIC000002" and fw[0][2] == 2
    res = schools.Resolver(ctx, mim)
    assert res.resolve("AAIC000002")[1] == "ipa_codice_miur"
    x, how = res.resolve("AAPC000003")                         # scuola annessa: il convitto dello stesso comune
    assert (x["Codice_IPA"], how) == ("istsc_aavc010000", "ipa_convitto_annesso")


# --- cessati: funzioni -----------------------------------------------------------------------------------------------

def test_cessati_cig_e_comuni(tmp):
    (tmp / "lavoro/release/2026-12/inputs/anac-cig").mkdir(parents=True)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["cig", "data_pubblicazione", "cf_amministrazione_appaltante", "CF_SA_DELEGANTE"])
    w.writerows([["A1", "2024-03-01", "00000000041", ""], ["A1", "2024-02-01", "00000000041", ""],
                 ["A2", "2025-11-01", "99999999999", "00000000041"], ["A3", "2025-01-01", "00000000042", ""]])
    d = tmp / "lavoro/release/2026-12/inputs/anac-cig"
    for i, f in enumerate(sources.CIG_FILES):          # elenco esplicito dei 24 file (0.5.1): tutti presenti
        with zipfile.ZipFile(d / f["name"], "w") as z:
            z.writestr(f["name"][:-4] + ".csv", buf.getvalue() if i == 0 else buf.getvalue().splitlines()[0] + "\n")
    ctx = fake_ctx(tmp, [])
    idx = ceased.cig_index(ctx, {"00000000041"})
    assert idx == {"00000000041": {"A1": "2024-02-01", "A2": "2025-11-01"}}   # CIG distinti, data più vecchia
    (d / sources.CIG_FILES[5]["name"]).unlink()            # un file mancante: errore, non un salto silenzioso
    with pytest.raises(FileNotFoundError):
        ceased.cig_index(ctx, {"00000000041"})
    (d / sources.CIG_FILES[5]["name"]).write_bytes(b"")
    (d / "cig_csv_2026_01.zip").write_bytes(b"")             # un file in più che il glob prenderebbe: errore
    with pytest.raises(FileNotFoundError):
        ceased.cig_index(ctx, {"00000000041"})
    assert ceased._norm_com("COMUNE DI SANT'ANGELO (PROVA)") == "SANT ANGELO"


# --- consolidamento -----------------------------------------------------------------------------------------------

def test_consolidamento_precedenza(tmp):
    ctx = fake_ctx(tmp, [row("1", "A"), row("2", "B"), row("3", "C")])
    ctx.__dict__["overrides"] = {"3": {"office_cf": "3"}}
    ds = [Decision("1", "ipa_cancelled_body", "status", "ceased", evidence="x"),
          Decision("1", "justice_office", "office", "office_of_ipa_entity", "m_dg", "80184430587", "Giustizia",
                   evidence="ufficio", office_name="A", extra={"text": "Ufficio"}),
          Decision("1", "removed_from_ipa", "flag", flag="removed_from_ipa", evidence="cancellato"),
          Decision("2", "chamber_of_commerce_merged", "status", "merged_into_ipa_entity", "cc_x", "9", "Camera",
                   confidence="measured", evidence="DM"),
          Decision("2", "chamber_special_company", "flag", flag="chamber_special_company", evidence="az"),
          Decision("3", "police_l190_host", "office", "office_of_ipa_entity", "XZR4RNHR", "8", "PS")]
    office, status, rep = run.consolidate(ctx, ds)
    assert [o["office_cf"] for o in office] == ["1"] and office[0]["rule_id"] == "justice_office"
    assert rep["manual_override_wins"] == ["3"]          # la riga rivista a mano prevale
    st = {s["cf"]: s for s in status}
    assert "1" not in st                                 # articolazione senza altre segnalazioni (removed_from_ipa tolta)
    assert (st["2"]["reason"], st["2"]["parent_relation"], st["2"]["flags"]) == \
        ("merged_into_ipa_entity", "successor", "chamber_special_company")


def test_eccezioni_e_regole_senza_doppioni(tmp):
    a, b = tmp / "a.csv", tmp / "b.csv"
    head = ",".join(ipa_offices.RULE_COLUMNS)
    a.write_text(head + "\n123,X,aggregate,office,,m_x,9,Ente,motivo,,fonte,,\n", encoding="utf-8")
    b.write_text(head + "\n123,X,aggregate,office,,m_x,9,Ente,motivo,,fonte,regola,measured\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ipa_offices.read_overrides(a, b)
    b.write_text(head + "\n124,Y,aggregate,office,,m_x,9,Ente,motivo,,prova per riga,regola,measured\n",
                 encoding="utf-8")
    links, _ = ipa_offices.build({}, ipa_offices.read_overrides(a, b), {"9": ("m_x", "Ente")})
    assert (links["124"].rule_id, links["124"].confidence) == ("regola", "measured")
    assert links["124"].source == "motivo — prova per riga" and links["123"].source == "motivo"


# --- registro: coerenza delle tabelle pubblicate --------------------------------------------------------------------

def test_registro_coerente():
    with open(REG / "office_rules.csv", encoding="utf-8", newline="") as f:
        office = list(csv.DictReader(f))
    with open(REG / "entity_status.csv", encoding="utf-8", newline="") as f:
        status = list(csv.DictReader(f))
    manual = {r["office_cf"] for r in ipa_offices.read_overrides()}
    ipa_offices.read_overrides(ipa_offices.OVERRIDES, ipa_offices.RULES)     # nessun CF in entrambi i file
    known = {r["id"] for r in rules.PRUNING_RULES}
    assert all(r["rule_id"] in known and r["confidence"] in ("measured", "candidate") for r in office)
    assert not manual & {r["office_cf"] for r in office}
    reasons = {"office_of_ipa_entity", "office_of_autonomous_entity", "already_in_ipa", "merged_into_ipa_entity",
               "ceased", "listed_company", "private_law_body", "public_administration_category"}
    for s in status:
        assert (s["reason"] in reasons and s["rule_id"] in known) or (not s["reason"] and s["flags"]), s["cf"]
        assert set(filter(None, s["flags"].split(";"))) <= set(rules.FLAGS)
        if s["reason"] in ("merged_into_ipa_entity",) and s["parent_cf"]:
            assert s["parent_relation"] == "successor"
    assert len({s["cf"] for s in status}) == len(status)
    for t in (REG / "office_rules.csv", REG / "entity_status.csv"):
        assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}", t.read_text(encoding="utf-8")), t.name
    ids = {s["id"] for s in sources.SOURCES}
    import export_extension as ext
    ids |= {s["id"] for s in ext.SOURCES}
    for r in rules.PRUNING_RULES + rules.BASE_RULES:
        assert r["sources"] and set(r["sources"]) <= ids, r["id"]
        assert re.fullmatch(r"[a-z0-9_]+", r["id"])


def test_casi_particolari_052():
    """0.5.2: un ente autonomo per ufficio scolastico regionale (18 teste, CF di SFE), nessun ufficio scolastico
    periferico autonomo o sotto m_pi, Fondo edifici di culto e Fondo PS autonomi e inclusi."""
    rows = {r["office_cf"]: r for r in ipa_offices.read_overrides(ipa_offices.OVERRIDES, ipa_offices.RULES)}
    heads = {cf for cf, r in rows.items() if r["autonomy"] == "autonomous" and r["parent_cf"] == "80185250588"}
    assert len(heads) == 18 and all(rows[cf]["office_name"].startswith("Ufficio scolastico regionale") for cf in heads)
    assert all("art. 75" in rows[cf]["basis"] for cf in heads)
    for cf, r in rows.items():
        if r.get("rule_id") == "school_office_mim" or (re.search(r"SCOLASTIC|PROVVEDITORATO AGLI", r["office_name"])
                                                       and cf not in heads):
            assert r["autonomy"] == "office" and r["parent_cf"] in heads, cf
    for cf, code in (("97051910582", "m_it"), ("80183070582", "XZR4RNHR")):
        assert rows[cf]["autonomy"] == "autonomous" and rows[cf]["parent_ipa_code"] == code
    with open(REG / "entity_status.csv", encoding="utf-8", newline="") as f:
        st = {r["cf"]: r for r in csv.DictReader(f)}
    assert st["97051910582"]["rule_id"] == st["80183070582"]["rule_id"] == "legal_person_by_law"
    assert "riga 155" in st["97051910582"]["evidence"]
    assert sum(1 for r in st.values() if r["rule_id"] == "school_regional_office") == 16


def test_uffici_scolastici_regionali(tmp):
    """0.5.2: ambito → ufficio regionale da SFE (anche dall'host), poi dalla regione AUSA; la testa è inclusa."""
    runrows = [row("80000000101", "USR LOMBARDIA DIREZIONE GENERALE", region="Lombardia"),
               row("80000000102", "UFFICIO X AMBITO TERRITORIALE DI MILANO", region="Lombardia"),
               row("80000000103", "UFFICIO SCOLASTICO PROVINCIALE", region="",
                   website="http://www.istruzionevicenza.it"),
               row("80000000104", "PROVVEDITORATO AGLI STUDI DI LUCCA", region="Toscana", province="Lucca"),
               row("80000000105", "PROVVEDITORATO AGLI STUDI", region="")]
    sfe = [{"Codice_IPA": "m_pi", "Descrizione_uo": d, "Codice_fiscale_sfe": cf} for d, cf in (
        ("RicezioneFattureContabilitaGenerale-Lombardia", "80000000101"), ("Ambito Territoriale di Milano", "80000000101"),
        ("RicezioneFattureContabilitaGenerale-Veneto", "80000000201"), ("Ambito Territoriale di Vicenza", "80000000201"),
        ("RicezioneFattureContabilitaGenerale-Toscana", "80000000301"))]
    head = {"autonomy": "autonomous", "parent_cf": "80185250588", "office_name": "USR"}
    ctx = fake_ctx(tmp, runrows, ipa_rows=[ipa("m_pi", "80185250588", "Ministero dell'istruzione e del merito")],
                   sfe=sfe, overrides={cf: dict(head, office_name=f"USR {cf}") for cf in
                                       ("80000000101", "80000000201", "80000000301")})
    ctx.__dict__["l190"] = {}
    fam = {r["cf"]: {"usr"} for r in runrows}
    ds = {d.cf: d for d in schools.Schools(ctx).usr_offices(fam)}
    assert (ds["80000000102"].reason, ds["80000000102"].parent_cf) == ("office_of_autonomous_entity", "80000000101")
    assert ds["80000000103"].parent_cf == "80000000201" and "host" in ds["80000000103"].evidence
    assert ds["80000000104"].parent_cf == "80000000301" and "regione AUSA" in ds["80000000104"].evidence
    assert ds["80000000105"].kind == "flag"
    assert (ds["80000000101"].rule_id, ds["80000000101"].reason) == ("school_regional_office",
                                                                     "public_administration_category")


def test_fonti_con_piu_file_e_leggi():
    """0.5.1 (verifica della riproduzione): elenco esplicito dei file, ids unici, laws.csv coerente col disco."""
    assert len(sources.BY_ID) == len(sources.SOURCES)
    for s in sources.SOURCES:
        if s.get("files"):
            names = [f["name"] for f in s["files"]]
            assert names == sorted(names) and len(set(names)) == len(names), s["id"]
            assert all(re.fullmatch(r"[0-9a-f]{64}", f["sha256"]) for f in s["files"]), s["id"]
    assert sources.files_digest([{"name": "b", "sha256": "2"}, {"name": "a", "sha256": "1"}]) == \
        __import__("hashlib").sha256(b"1  a\n2  b").hexdigest()
    import export_extension as ext
    dup = [{"id": "ipa_ou_20261201", "name": "x", "url": "", "downloaded": "", "path": "lavoro/altro.json",
            "used_for": ""}]
    old = ext.SOURCES
    try:
        ext.SOURCES = old + dup
        with pytest.raises(ValueError):          # stesso id, file diversi: l'export si ferma
            ext.all_sources(ROOT)
    finally:
        ext.SOURCES = old
    with open(REG / "pruning" / "laws.csv", encoding="utf-8", newline="") as f:
        laws = list(csv.DictReader(f))
    for r in laws:
        fs, hs = [x for x in r["frozen_file"].split(";") if x], [x for x in r["sha256"].split(";") if x]
        assert len(fs) == len(hs), r["law_id"]
        assert all(re.fullmatch(r"[0-9a-f]{64}", h) for h in hs), r["law_id"]
        for f, h in zip(fs, hs):
            assert f.startswith(sources.INPUTS_REL + "/"), r["law_id"]
            if (ROOT / f).exists():
                assert sources.sha256_file(ROOT / f) == h, r["law_id"]


def test_scrub():
    assert scrub("PEC abc.def@pec.istruzione.it e @x") == "PEC casella su pec.istruzione.it e @x"


@pytest.mark.skipif(not os.environ.get("VPA_SLOW") or not (ROOT / sources.INPUTS_REL).exists(),
                    reason="riproduzione completa delle regole (≈90 s, fonti congelate in lavoro/): VPA_SLOW=1")
def test_registro_riproducibile():
    assert run.main(["--check"]) == 0


def test_identificatori_in_inglese():
    for k in [*rules.FLAGS, *(r["id"] for r in rules.PRUNING_RULES), *run.STATUS_COLUMNS, *run.OFFICE_COLUMNS]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
    assert json.dumps(rules.PRECEDENCE)
