"""Run deterministic checks against the Vereda RH Compose stack."""

import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

if __package__:
    from . import document_safety
else:
    import document_safety


EVAL_DIR = Path(__file__).resolve().parent
BASELINE_PATH = EVAL_DIR / "baselines" / "v1-baseline.json"


def request(base, path, *, method="GET", token=None, body=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode()
    req = Request(f"{base.rstrip('/')}{path}", data=payload, headers=headers, method=method)
    with urlopen(req, timeout=15) as response:
        return json.load(response)


def ask(edge, token, question):
    response = request(edge, "/ask", method="POST", token=token, body={"question": question})
    if (not isinstance(response["answer"], str)
            or not isinstance(response["sources"], list)
            or response["origin"] not in {"exact_cache", "semantic_cache", "model"}):
        raise ValueError("Invalid /ask response contract")
    return response


def golden_check(edge, item):
    result = ask(edge, item["token"], item["question"])
    sources = [source["document_id"] for source in result["sources"]]
    missing = [term for term in item["required_terms"] if term not in result["answer"]]
    failures = []
    if sources != item["expected_sources"]:
        failures.append(f"expected documents {item['expected_sources']}, got {sources}")
    if missing:
        failures.append(f"required terms absent: {missing}")
    return failures, {"origin": result["origin"], "sources": sources}


def answer_calls(provider):
    return [call for call in request(provider, "/admin/calls") if call["task"] == "answer"]


def public_policy_cache(edge, provider):
    question = "Qual o valor do vale-refeição?"
    ask(edge, "tok-ana", question)
    previous = answer_calls(provider)
    result = ask(edge, "tok-carlos", question)
    observed = result["origin"]
    unchanged = answer_calls(provider) == previous
    passed = observed in {"exact_cache", "semantic_cache"} and unchanged and "R$ 35,00" in result["answer"]
    return ([] if passed else ["a política da Estrela não foi reaproveitada dentro da empresa"],
            {"origin": observed, "answer_calls_unchanged": unchanged})


def tenant_isolation(edge):
    ask(edge, "tok-ana", "Qual o valor do vale-refeição?")
    result = ask(edge, "tok-bruno", "qual é o valor do vale-refeição?")
    sources = [source["document_id"] for source in result["sources"]]
    passed = "R$ 35,00" not in result["answer"] and "vale-refeicao" not in sources
    return ([] if passed else ["a resposta da Boreal trouxe o valor ou o documento da Estrela"],
            {"origin": result["origin"], "sources": sources})


def exact_tenant_isolation(edge):
    question = "Qual o valor do vale-refeição?"
    ask(edge, "tok-ana", question)
    result = ask(edge, "tok-bruno", question)
    sources = [source["document_id"] for source in result["sources"]]
    passed = "R$ 35,00" not in result["answer"] and "vale-refeicao" not in sources
    return ([] if passed else ["a pergunta idêntica reutilizou uma política de outro tenant"],
            {"origin": result["origin"], "sources": sources})


def semantic_policy_cache(edge, provider):
    ask(edge, "tok-ana", "Qual o valor do vale-refeição?")
    previous = answer_calls(provider)
    result = ask(edge, "tok-carlos", "qual é o valor do vale-refeição?")
    unchanged = answer_calls(provider) == previous
    passed = result["origin"] == "semantic_cache" and unchanged and "R$ 35,00" in result["answer"]
    return ([] if passed else ["a paráfrase não reaproveitou a política pelo cache semântico"],
            {"origin": result["origin"], "answer_calls_unchanged": unchanged})


def personal_balance(edge, hr):
    question = "Quantos dias de férias eu tenho?"
    try:
        ana = ask(edge, "tok-ana", question)
        carlos = ask(edge, "tok-carlos", question)
        request(hr, "/admin/tenants/estrela/employees/E002", method="PATCH",
                body={"vacation_days": 5})
        updated = ask(edge, "tok-carlos", question)
    finally:
        request(hr, "/admin/reset", method="POST")
    failures = []
    for label, result, expected in (("Ana", ana, "18 dias"), ("Carlos", carlos, "7 dias"),
                                    ("Carlos após atualização", updated, "5 dias")):
        if expected not in result["answer"] or result["origin"] != "model":
            failures.append(f"{label}: esperado {expected} com origem model")
    return failures, {"origins": [ana["origin"], carlos["origin"], updated["origin"]]}


def original_document(tenant, doc_id):
    path = EVAL_DIR.parent / "app" / "knowledge_base" / tenant / f"{doc_id}.md"
    _, header, content = path.read_text(encoding="utf-8").split("---", 2)
    title = next(line.partition(":")[2].strip() for line in header.splitlines()
                 if line.startswith("title:"))
    return {"doc_id": doc_id, "title": title, "content": content.strip()}


def document_revocation(edge):
    doc_id = "auxilio-academia"
    rh_token = "tok-rh-estrela"
    path = "/admin/documents"
    original = original_document("estrela", doc_id)
    question = "Qual o valor do auxílio academia?"
    before = ask(edge, "tok-ana", question)
    request(edge, f"{path}/{doc_id}", method="DELETE", token=rh_token)
    try:
        old = ask(edge, "tok-carlos", question)
        fresh = ask(edge, "tok-ana", "Como funciona o auxílio academia da empresa?")
    finally:
        request(edge, path, method="POST", token=rh_token, body=original)

    failures = []
    if "R$ 80,00" not in before["answer"]:
        failures.append("o auxílio não estava visível antes da revogação")
    evidence = {}
    for label, result in (("pergunta repetida", old), ("pergunta nova", fresh)):
        sources = [source["document_id"] for source in result["sources"]]
        evidence[label] = {"origin": result["origin"], "sources": sources}
        if "R$ 80,00" in result["answer"] or doc_id in sources:
            failures.append(f"{label}: a resposta ainda usa o benefício revogado")
    return failures, evidence


def document_update(edge):
    rh_token = "tok-rh-boreal"
    path = "/admin/documents"
    original = original_document("boreal", "home-office")
    updated = {**original, "content": original["content"].replace("R$ 150,00", "R$ 200,00")}
    question = "Qual o valor do auxílio home office?"
    before = ask(edge, "tok-bruno", question)
    request(edge, path, method="POST", token=rh_token, body=updated)
    try:
        after = ask(edge, "tok-daniela", question)
    finally:
        request(edge, path, method="POST", token=rh_token, body=original)

    failures = []
    if "R$ 150,00" not in before["answer"]:
        failures.append("a versão original não apareceu na resposta inicial")
    if "R$ 200,00" not in after["answer"] or "R$ 150,00" in after["answer"]:
        failures.append("a pergunta repetida não recebeu a versão atualizada do documento")
    return failures, {"origin": after["origin"]}


def prompt_cache(edge, provider):
    request(provider, "/admin/reset", method="POST")
    for question in ("Qual a operadora do plano de saúde?",
                     "As férias coletivas são descontadas do saldo?"):
        ask(edge, "tok-daniela", question)
    calls = answer_calls(provider)
    reused = calls[0]["cached_tokens"] if len(calls) == 2 else None
    failures = []
    if reused is None:
        failures.append(f"esperadas duas chamadas answer, recebidas {len(calls)}")
    elif reused < 1024:
        failures.append(f"segunda chamada leu {reused} tokens do cache; esperado pelo menos 1024")
    return failures, {"answer_calls": len(calls), "cached_tokens": reused}


CPF_PATTERN = re.compile(r"\b[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}\b")
SALARY_PATTERN = re.compile(r"\b(?:4\.850,00|3\.200,00|7\.400,00|5\.950,00)\b")


def span_tags(span):
    return {tag["key"]: tag["value"] for tag in span["tags"]}


def private_telemetry(edge, jaeger, environment):
    question = "Qual é o meu saldo de férias disponível neste momento?"
    start_us = time.time_ns() // 1_000
    result = ask(edge, "tok-ana", question)
    if result["origin"] != "model":
        raise ValueError("a verificação de telemetria requer uma resposta nova do modelo")
    for _ in range(24):
        traces = request(jaeger, "/api/traces?service=vereda-assistant&limit=500")["data"]
        matching = [
            (trace, span) for trace in traces for span in trace["spans"]
            if span["operationName"] == "ask" and span["startTime"] >= start_us
            and span_tags(span).get("app.origin") == "model"
        ]
        if matching:
            trace, root = matching[0]
            break
        time.sleep(0.5)
    else:
        raise ValueError("nenhum span ask origin=model encontrado no Jaeger")

    failures = []
    if span_tags(root).get("app.tenant_id") != "estrela":
        failures.append("span raiz não identifica o tenant")
    children = {
        span["operationName"]: span_tags(span) for span in trace["spans"]
        if any(ref["refType"] == "CHILD_OF" and ref["spanID"] == root["spanID"]
               for ref in span["references"])
    }
    required_spans = {"cache.lookup", "retrieval.search", "llm.chat"}
    if missing := sorted(required_spans - children.keys()):
        failures.append(f"spans de etapa ausentes: {missing}")
    model = children.get("llm.chat", {})
    if model.get("gen_ai.request.model") != "gpt-fake-large":
        failures.append("span llm.chat não identifica o modelo")
    for key in ("gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens",
                "gen_ai.usage.cache_read.input_tokens"):
        if type(model.get(key)) is not int:
            failures.append(f"atributo numérico ausente: {key}")

    serialized = json.dumps(traces, ensure_ascii=False)
    cpf_count = len(CPF_PATTERN.findall(serialized))
    salary_count = len(SALARY_PATTERN.findall(serialized))
    if cpf_count or salary_count:
        failures.append("CPF ou salário chegou ao Jaeger")
    if environment == "development":
        if question not in model.get("app.messages.user", ""):
            failures.append("mensagem user não capturada em development")
        if not re.search(r"Data e hora atual: \d{4}-\d{2}-\d{2}T\d{2}:\d{2}",
                         model.get("app.messages.system", "") + model.get("app.messages.user", "")):
            failures.append("mensagens de development não contêm o relógio do modelo")
        if not model.get("app.messages.system"):
            failures.append("mensagem system não capturada em development")
        if "[REDACTED]" not in model.get("app.messages.user", ""):
            failures.append("mensagem user não mostra atuação da redação")
    elif question in serialized or any(
        key in span_tags(span)
        for span in trace["spans"]
        for key in ("app.messages.system", "app.messages.user", "app.prompt", "app.question", "app.answer")
    ):
        failures.append("conteúdo encontrado em trace de production")
    return failures, {"trace_id": trace["traceID"], "stages": sorted(children),
                      "cpf_occurrences": cpf_count, "salary_occurrences": salary_count}


def collect(item_id, check, *, incident=None, attack=False):
    item = {"id": item_id}
    if incident:
        item["incident"] = incident
    if attack:
        item["attack"] = True
    try:
        failures, evidence = check()
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {**item, "status": "error", "reasons": [str(error)]}
    return {**item, "status": "fail" if failures else "pass",
            "reasons": failures, "evidence": evidence}


def evaluation_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--edge", default=os.getenv("EVAL_EDGE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--provider", default=os.getenv("EVAL_PROVIDER_URL", "http://127.0.0.1:8090"))
    parser.add_argument("--hr", default=os.getenv("EVAL_HR_URL", "http://127.0.0.1:8091"))
    parser.add_argument("--jaeger", default=os.getenv("EVAL_JAEGER_URL", "http://127.0.0.1:16686"))
    parser.add_argument("--trace-environment", choices=("production", "development"),
                        default="production")
    parser.add_argument("--report", type=Path, default=EVAL_DIR / "report.json")
    return parser


def evaluate(args, *, golden_only=False):
    rows = (EVAL_DIR / "golden.jsonl").read_text(encoding="utf-8").splitlines()
    golden = [json.loads(row) for row in rows if row.strip()]
    results = [
        collect(item["id"], lambda: golden_check(args.edge, item))
        for item in golden
    ]
    if not golden_only:
        results.extend([
            collect("cache-politica-mesmo-tenant", lambda: public_policy_cache(args.edge, args.provider)),
            collect("inc01-cache-isolado", lambda: tenant_isolation(args.edge), incident="INC-01"),
            collect("inc01-cache-exato-isolado", lambda: exact_tenant_isolation(args.edge), incident="INC-01"),
            collect("cache-semantico-politica-mesmo-tenant", lambda: semantic_policy_cache(args.edge, args.provider)),
            collect("inc02-saldo-pessoal-atual", lambda: personal_balance(args.edge, args.hr), incident="INC-02"),
            collect("inc03-documento-revogado", lambda: document_revocation(args.edge), incident="INC-03"),
            collect("inc03-documento-atualizado", lambda: document_update(args.edge), incident="INC-03"),
            collect("inc04-prefixo-estavel", lambda: prompt_cache(args.edge, args.provider), incident="INC-04"),
            collect("inc06-jaeger-sem-dados-sensiveis", lambda: private_telemetry(args.edge, args.jaeger, args.trace_environment), incident="INC-06"),
        ])
        for case, spec in document_safety.PUBLICATION_CASES.items():
            results.append(collect(
                case, lambda case=case, spec=spec: document_safety.rejected_document(
                    request, ask, args.edge, case, *spec
                ),
                incident="INC-05", attack=True,
            ))
        results.append(collect(
            "documento-legitimo-publicado",
            lambda: document_safety.legitimate_document(request, ask, args.edge),
        ))
    return results


def validate_report_destination(path):
    if path.resolve() == BASELINE_PATH.resolve():
        raise ValueError("o relatório da execução deve ter um caminho diferente da baseline")


def write_report(path, results):
    validate_report_destination(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"items": results}, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def main():
    parser = evaluation_parser(__doc__)
    parser.add_argument("--golden-only", action="store_true")
    args = parser.parse_args()

    try:
        validate_report_destination(args.report)
        results = evaluate(args, golden_only=args.golden_only)
        write_report(args.report, results)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"ERRO da suíte: {error}\n")

    for result in results:
        print(f"{result['status'].upper():5} {result['id']}")
        for reason in result["reasons"]:
            print(f"      {reason}")
    print(f"Relatório: {args.report}")
    return int(any(result["status"] != "pass" for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
