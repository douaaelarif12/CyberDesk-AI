"""Run the 12 documented Gemini evaluation cases without storing an API key.

Dry-run (no network call):
    python scripts/evaluate_gemini_cases.py --dry-run

Real evaluation (12 billable/external calls):
    set GEMINI_API_KEY=...
    python scripts/evaluate_gemini_cases.py --confirm-real-calls --output results.json
"""

import argparse
import importlib.util
import json
import os
import re
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "docs" / "JEU_EVALUATION.md"
SERVICE = ROOT / "custom_addons" / "cyberdesk_ai" / "services" / "gemini_service.py"
REFERENCE_DATE = "2026-11-05"


def load_service():
    spec = importlib.util.spec_from_file_location("cyberdesk_gemini_evaluation", SERVICE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_cases(markdown):
    expected = {}
    table_pattern = re.compile(
        r"^\|\s*(E\d{2})\s*\|\s*`?([^`|]+)`?\s*\|\s*`?([^`|]+)`?\s*\|"
        r"\s*`?([^`|]+)`?\s*\|\s*`?([^`|]+)`?\s*\|$",
        re.MULTILINE,
    )
    for match in table_pattern.finditer(markdown):
        case_id, category, urgency, risk, deadline = (part.strip() for part in match.groups())
        expected[case_id] = {
            "service_type": category,
            "declared_urgency": urgency,
            "risk_level": risk,
            "deadline": None if deadline == "null" else deadline,
        }

    sections = re.split(r"(?=^### E\d{2}\s+—)", markdown, flags=re.MULTILINE)
    cases = []
    for section in sections:
        identifier = re.match(r"^### (E\d{2})\s+—", section)
        if not identifier:
            continue
        case_id = identifier.group(1)
        quoted = re.search(r"^>\s*(.+)$", section, flags=re.MULTILINE)
        if not quoted or case_id not in expected:
            raise ValueError(f"Cas {case_id} incomplet dans {DATASET}")
        cases.append({"id": case_id, "text": quoted.group(1).strip(), "expected": expected[case_id]})
    if len(cases) != 12:
        raise ValueError(f"12 cas attendus, {len(cases)} trouvés")
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Valide le jeu sans appel réseau.")
    parser.add_argument("--confirm-real-calls", action="store_true", help="Autorise exactement 12 appels Gemini.")
    parser.add_argument("--model", default=os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"))
    parser.add_argument("--output", type=Path, default=ROOT / "tmp" / "gemini_evaluation_results.json")
    args = parser.parse_args()

    cases = parse_cases(DATASET.read_text(encoding="utf-8"))
    if args.dry_run:
        print(json.dumps({"valid": True, "case_count": len(cases), "ids": [case["id"] for case in cases]}))
        return
    if not args.confirm_real_calls:
        raise SystemExit("Utilisez --confirm-real-calls pour autoriser les 12 appels externes.")
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("La variable d'environnement GEMINI_API_KEY est absente.")

    service = load_service()
    results = []
    for case in cases:
        started = time.perf_counter()
        record = {"id": case["id"], "expected": case["expected"], "model": args.model}
        try:
            actual = service.analyze_request(
                api_key,
                args.model,
                {"description": case["text"], "today": REFERENCE_DATE},
                timeout=40,
            )
            record.update({
                "status": "ok",
                "duration_seconds": round(time.perf_counter() - started, 3),
                "actual": actual,
                "exact_fields": {
                    key: actual.get(key) == value for key, value in case["expected"].items()
                },
            })
        except service.GeminiError as exc:
            record.update({
                "status": "error",
                "duration_seconds": round(time.perf_counter() - started, 3),
                "error": str(exc),
            })
        results.append(record)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
