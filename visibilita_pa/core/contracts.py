"""Contratti dati (ROADMAP R0.6): caricamento degli schemi da `schemas/` e validazione.

Validatore minimo e senza dipendenze di un sottoinsieme di JSON Schema: `type`, `required`,
`properties`, `items`, `enum`, `const`. Abbastanza per i contratti 0.x; se i contratti
cresceranno, si valuterà la libreria `jsonschema` (decisione da annotare in METODO.md).
"""
from __future__ import annotations

import json
from pathlib import Path

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"

_TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float),
          "boolean": bool, "null": type(None)}


def load(name: str, version: str = "0.1") -> dict:
    return json.loads((SCHEMAS_DIR / name / f"{version}.schema.json").read_text(encoding="utf-8"))


def errors(instance, schema: dict, path: str = "$") -> list[str]:
    out: list[str] = []
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        if not any(isinstance(instance, _TYPES[x]) for x in types if x in _TYPES):
            return [f"{path}: atteso {t}, trovato {type(instance).__name__}"]
        if "integer" in types and isinstance(instance, bool):
            return [f"{path}: atteso integer, trovato bool"]
    if "enum" in schema and instance not in schema["enum"]:
        out.append(f"{path}: {instance!r} non è fra {schema['enum']}")
    if "const" in schema and instance != schema["const"]:
        out.append(f"{path}: {instance!r} != {schema['const']!r}")
    if isinstance(instance, dict):
        for k in schema.get("required", []):
            if k not in instance:
                out.append(f"{path}.{k}: campo obbligatorio assente")
        for k, sub in (schema.get("properties") or {}).items():
            if k in instance:
                out.extend(errors(instance[k], sub, f"{path}.{k}"))
    if isinstance(instance, list) and schema.get("items"):
        for i, x in enumerate(instance):
            out.extend(errors(x, schema["items"], f"{path}[{i}]"))
    return out


def validate(instance, name: str, version: str = "0.1") -> None:
    """Solleva ValueError con l'elenco completo degli errori; ritorna None se valido."""
    e = errors(instance, load(name, version))
    if e:
        raise ValueError(f"{name}/{version}: " + "; ".join(e))
