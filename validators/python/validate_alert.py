"""Lightweight validator for ar-weather-alert-schema payloads.

Uses `jsonschema` if installed; otherwise falls back to standard-library
structural validation so it can run with zero dependencies.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

VALID_SEVERITIES = {"info", "watch", "warning", "emergency"}
REQUIRED_FIELDS = ("id", "event", "severity", "region", "issuedAt")


def validate_basic(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    if not isinstance(payload, dict):
        return ["Payload must be a JSON object."]

    for field in REQUIRED_FIELDS:
        if field not in payload or not isinstance(payload[field], str) or not payload[field].strip():
            errors.append(f"Missing or invalid required string field: '{field}'")

    severity = payload.get("severity")
    if severity is not None and severity not in VALID_SEVERITIES:
        errors.append(f"Invalid severity '{severity}'. Must be one of: {sorted(VALID_SEVERITIES)}")

    coords = payload.get("coordinates")
    if coords is not None:
        if not isinstance(coords, dict):
            errors.append("'coordinates' must be an object with 'lat' and 'lng'.")
        else:
            lat, lng = coords.get("lat"), coords.get("lng")
            if not isinstance(lat, (int, float)) or not (-90 <= lat <= 90):
                errors.append("'coordinates.lat' must be a number between -90 and 90.")
            if not isinstance(lng, (int, float)) or not (-180 <= lng <= 180):
                errors.append("'coordinates.lng' must be a number between -180 and 180.")

    return errors


def validate_file(json_path: Path, schema_path: Path | None = None) -> list[str]:
    payload = json.loads(json_path.read_text(encoding="utf-8"))

    if schema_path and schema_path.exists():
        try:
            import jsonschema  # type: ignore

            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            validator = jsonschema.Draft202012Validator(schema)
            return [f"{list(err.path)}: {err.message}" for err in validator.iter_errors(payload)]
        except ImportError:
            pass

    return validate_basic(payload)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validators/python/validate_alert.py <path-to-alert.json>")
        sys.exit(1)

    target = Path(sys.argv[1])
    default_schema = Path(__file__).resolve().parents[2] / "schemas" / "alert.schema.json"
    issues = validate_file(target, default_schema)

    if issues:
        print(f"INVALID ({target.name}):")
        for issue in issues:
            print(f"  - {issue}")
        sys.exit(1)

    print(f"VALID: {target.name}")
