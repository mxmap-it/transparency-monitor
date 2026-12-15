# T-010 — Percorsi POSIX nel manifest dello snapshot (tools/release/snapshot.py)

**Stato:** chiuso il 15/12/2026.

**Che cosa.** I percorsi `rel` e `name` del manifest si costruivano con `str(Path)`: su Windows escono con le barre
rovesciate (`lavoro\res\k.txt`). Le copie dello strumento negli altri progetti (ACO, osservatorio, opensource1st)
girano anche nella CI Windows, dove 3 test fallivano. ACO li ha solo saltati su win32 (b91f8e7).

**Perché.** Il manifest è un formato pubblico: i percorsi devono essere uguali su ogni sistema.

**Piano.**
- [x] `.as_posix()` dove si costruiscono `rel` e `name` (3 punti). Su Linux nulla cambia.
- [x] Test completi verdi.
- [ ] Le altre copie riprendono la modifica (le gestiscono le loro sessioni).

**Fatto quando.** Il manifest ha solo `/` su ogni sistema.
