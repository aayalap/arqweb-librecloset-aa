
#!/usr/bin/env bash

set -Eeuo pipefail

cd "$(dirname "$0")/.."

mkdir -p resultados

"${PYTHON:-python3}" - <<'PY'
import json
import sys
import xml.etree.ElementTree as ET

from pathlib import Path


def read_tests(path):
    results = []

    try:
        root = ET.parse(path).getroot()

        for case in root.iter("testcase"):
            passed = not any(
                case.find(tag) is not None
                for tag in ["failure", "error", "skipped"]
            )

            results.append({
                "name": case.get("name", ""),
                "passed": passed
            })

    except (OSError, ET.ParseError):
        return []

    return results


unit = read_tests("resultados/unit.xml")
e2e = read_tests("resultados/e2e.xml")


requirements = {
    "R1": {
        "unit": [
            "test_r1_bcrypt",
            "test_r1_client_storage",
            "test_t1_issue_token",
            "test_r1_invalid_client"
        ],
        "e2e": [
            "test_t1_authentication"
        ]
    },
    "R2": {
        "unit": [
            "test_t1_missing_token",
            "test_t1_valid_token",
            "test_t2_expired_token",
            "test_t2_tampered_payload",
            "test_t2_alg_none"
        ],
        "e2e": [
            "test_t1_authentication",
            "test_t2_invalid_tokens"
        ]
    },
    "R3": {
        "unit": [
            "test_r3_storage_unavailable"
        ],
        "e2e": [
            "test_t3_fail_closed"
        ]
    },
    "R4": {
        "unit": [
            "test_t4_scope_matrix",
            "test_t4_revocation_without_permission",
            "test_t4_revoke_token"
        ],
        "e2e": [
            "test_t4_scopes_and_revocation"
        ]
    },
    "R5": {
        "unit": [
            "test_r5_metrics_and_logs"
        ],
        "e2e": [
            "test_r5_observability"
        ]
    }
}


def evaluate(cases, expected):
    problems = []
    count = 0

    for name in expected:
        matching = [
            case for case in cases
            if case["name"] == name
            or case["name"].startswith(name + "[")
        ]

        if not matching:
            problems.append(f"Prueba ausente: {name}")
            continue

        if name == "test_t4_scope_matrix" and len(matching) != 9:
            problems.append("Matriz de scopes incompleta")

        for case in matching:
            count += 1

            if not case["passed"]:
                problems.append(
                    f"No aprobada: {case['name']}"
                )

    return count, problems


results = []

for requirement, tests in requirements.items():

    unit_count, unit_problems = evaluate(
        unit, tests["unit"]
    )

    e2e_count, e2e_problems = evaluate(
        e2e, tests["e2e"]
    )

    problems = unit_problems + e2e_problems

    passed = not problems

    detail = (
        f"{unit_count} pruebas unitarias y "
        f"{e2e_count} pruebas E2E aprobadas"
        if passed
        else "; ".join(problems)
    )

    results.append({
        "id": requirement,
        "resultado": "pasa" if passed else "falla",
        "detalle": detail
    })


path = Path("resultados/verificacion.json")

path.write_text(
    json.dumps(
        results,
        indent=2,
        ensure_ascii=False
    ) + "\n",
    encoding="utf-8"
)

print(path.read_text(encoding="utf-8"))

sys.exit(
    0 if all(
        item["resultado"] == "pasa"
        for item in results
    ) else 1
)
PY
