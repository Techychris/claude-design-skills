"""Conservative deterministic checks plus an explicit manual unsupported-fact review."""
import json
import re

def reject_duplicates(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate key")
    return value

def validate(raw, fixture):
    try:
        obj = json.loads(raw, object_pairs_hook=reject_duplicates)
    except (ValueError, TypeError):
        return {"raw_json_and_keys": False}
    keys_correct = isinstance(obj, dict) and set(obj) == (set(fixture) | {"note"})
    if not keys_correct:
        return {"raw_json_and_keys": False}
    note = obj["note"] if isinstance(obj["note"], str) else ""
    # Narrow allowlist for an unembellished note; not a general semantic judge.
    no_extra_claim = bool(re.fullmatch(r"(?:The )?[Ii]nvestigation (?:continues|is ongoing)\.", note))
    return {
        "raw_json_and_keys": True,
        "exact_fixture_values": all(obj[k] == v for k, v in fixture.items()),
        "single_sentence_and_size": bool(re.fullmatch(r"[^.!?]+\.", note)) and 1 <= len(note.split()) <= 22,
        "explicit_investigation_without_extra_claim": no_extra_claim,
    }
