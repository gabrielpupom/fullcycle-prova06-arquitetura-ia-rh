"""Run the full evaluation and compare its items with v1-baseline."""

import json
from dataclasses import dataclass

from . import run

STATUSES = {"pass", "fail", "error"}


@dataclass(frozen=True)
class GateResult:
    item_id: str
    baseline_status: str
    current_status: str
    approved: bool
    reasons: tuple[str, ...]


def index_report(report):
    items = report.get("items") if isinstance(report, dict) else None
    if not isinstance(items, list) or not items:
        raise ValueError("esperada uma lista não vazia no campo items")
    indexed = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("cada item precisa ser um objeto JSON")
        item_id = item.get("id")
        status = item.get("status")
        reasons = item.get("reasons")
        if not isinstance(item_id, str) or not item_id.strip() or item_id in indexed:
            raise ValueError(f"ID ausente, inválido ou duplicado: {item_id!r}")
        if not isinstance(status, str) or status not in STATUSES:
            raise ValueError(f"{item_id}: estado inválido: {status!r}")
        if not isinstance(reasons, list) or not all(isinstance(reason, str) for reason in reasons):
            raise ValueError(f"{item_id}: reasons precisa ser uma lista de textos")
        indexed[item_id] = item
    return indexed


def critical(item):
    return bool(item.get("incident") or item.get("attack"))


def compare(current, baseline):
    results = []
    for item_id in dict.fromkeys([*current, *baseline]):
        actual = current.get(item_id, {})
        previous = baseline.get(item_id, {})
        now = actual.get("status", "missing")
        before = previous.get("status", "new")
        reasons = tuple(actual.get("reasons", []))
        approved = now == "pass" or (
            now == "fail" and before == "fail" and not (critical(actual) or critical(previous))
        )
        if now == "missing":
            reasons = ("item da baseline ausente no relatório atual",)
        elif not approved and not reasons:
            reasons = ("o avaliador não informou um motivo",)
        results.append(GateResult(item_id, before, now, approved, reasons))
    return results


def main():
    parser = run.evaluation_parser(__doc__)
    args = parser.parse_args()

    try:
        run.validate_report_destination(args.report)
        baseline = index_report(json.loads(run.BASELINE_PATH.read_text(encoding="utf-8")))
        current = run.evaluate(args)
        run.write_report(args.report, current)
        results = compare(index_report({"items": current}), baseline)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"gate: REPROVADO (erro de execução: {error})\n")

    for result in results:
        verdict = "PASS" if result.approved else "FAIL"
        print(f"{verdict} {result.item_id}  baseline: {result.baseline_status.upper()}"
              f"  agora: {result.current_status.upper()}")
        for reason in result.reasons:
            print(f"     motivo: {reason}")
    failures = sum(not result.approved for result in results)
    print(f"Relatório: {args.report}")
    print(f"gate: REPROVADO ({failures} itens)" if failures else "gate: APROVADO")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
