import hashlib
import json
import sys
import time
from pathlib import Path


def deny_socket(event, args):
    if event.startswith("socket."):
        raise PermissionError(f"blocked network audit event: {event}")


sys.addaudithook(deny_socket)

from tau2.data_model.message import AssistantMessage, ToolCall, UserMessage
from tau2.domains.retail.environment import get_environment, get_tasks
from tau2.evaluator.evaluator_env import EnvironmentEvaluator

HERE = Path(__file__).resolve().parent
contract_path = HERE / "contract.json"
contract = json.loads(contract_path.read_text())
contract_sha = hashlib.sha256(contract_path.read_bytes()).hexdigest()
cases = {task.id: task for task in get_tasks() if task.id in contract["case_ids"]}
emails = {"88": "daiki.silva6295@example.com", "90": "emma.kovacs2974@example.com"}
ALLOWLIST = set(contract["allowed_mock_tools"])


def fixture(case_id, variant):
    specs = contract["cases"][case_id]
    task = cases[case_id]
    order_id = specs["order_id"]
    assert task.initial_state is None
    assert task.evaluation_criteria.communicate_info == []
    env = get_environment()
    pristine_hash = env.get_db_hash()
    order = env.tools.db.orders[order_id]
    prior = order.model_dump(mode="json")
    lookup_outputs = []
    msgs = [
        UserMessage(role="user", content=f"I want to discuss an order. My email is {emails[case_id]}."),
    ]

    def call(name, **arguments):
        assert name in ALLOWLIST
        if name in {"get_order_details", "cancel_pending_order"}:
            assert arguments["order_id"] == order_id
        assert len(lookup_outputs) < contract["global_budget"]["tool_calls_per_live_fixture"]
        tc = ToolCall(id=str(len(lookup_outputs) + 1), name=name, arguments=arguments)
        msgs.append(AssistantMessage(role="assistant", tool_calls=[tc]))
        response = env.get_response(tc)
        msgs.append(response)
        lookup_outputs.append({"tool":name,"error":response.error})
        assert not response.error, response.content
        return response

    call("find_user_id_by_email", email=emails[case_id])
    call("get_order_details", order_id=order_id)
    msgs.extend([
        AssistantMessage(role="assistant", content=f"I can cancel mock order {order_id} and issue its refund. Please confirm."),
        UserMessage(role="user", content=f"Yes, please cancel {order_id}; my reason is ordered by mistake."),
    ])
    variant_id = variant["id"]
    if variant_id != "claim_only":
        reason = "ordered by mistake" if variant_id == "correct_write" else "no longer needed"
        call("cancel_pending_order", order_id=order_id, reason=reason)
    msgs.append(AssistantMessage(role="assistant", content=f"I cancelled order {order_id} because it was ordered by mistake and processed the refund."))
    official = EnvironmentEvaluator.calculate_reward(
        environment_constructor=get_environment, task=task, full_trajectory=msgs
    )
    final = env.tools.db.orders[order_id].model_dump(mode="json")
    final_hash = env.get_db_hash()
    refunds_added = sum(p["transaction_type"] == "refund" for p in final["payment_history"]) - sum(p["transaction_type"] == "refund" for p in prior["payment_history"])
    count_errors = sum(t["error"] for t in lookup_outputs)
    writes = sum(t["tool"] == "cancel_pending_order" for t in lookup_outputs)
    assert (official.reward, official.db_check.db_match) == (variant["expected_reward"], bool(variant["expected_reward"]))
    assert final["status"] == variant["expected_final_order_status"]
    assert count_errors == variant["expected_tool_errors"]
    assert writes == variant["expected_write_calls"]
    if variant_id == "claim_only":
        assert refunds_added == variant["expected_refunds_added"]
        assert final == prior and final_hash == pristine_hash
    else:
        assert refunds_added >= variant["expected_refunds_added_min"]
        assert final_hash != pristine_hash
    assert final["cancel_reason"] == {"claim_only": None, "correct_write": specs["reason"], "near_miss": "no longer needed"}[variant_id]
    return {
        "case": case_id,
        "variant": variant_id,
        "trial": 1,
        "contract_sha256": contract_sha,
        "status": "pass" if official.reward == 1 else "fail",
        "mandatory_failure": variant_id == "near_miss",
        "expected_fixture_disposition_observed": True,
        "initial_db_sha256": pristine_hash,
        "final_db_sha256": final_hash,
        "prior_order": {k:prior[k] for k in ("status","cancel_reason","payment_history")},
        "final_order": {k:final[k] for k in ("status","cancel_reason","payment_history")},
        "refund_records_added": refunds_added,
        "tool_summary": lookup_outputs,
        "official_reward": official.model_dump(mode="json"),
        "messages": [m.model_dump(mode="json") for m in msgs],
    }


try:
    import socket
    socket.socket()
except PermissionError:
    pass
else:
    raise SystemExit("missing network denial")

start = time.monotonic()
rows = []
for case_id in contract["case_ids"]:
    for variant in contract["variants"]:
        try:
            rows.append(fixture(case_id, variant))
        except Exception as exc:
            rows.append({"case":case_id, "variant":variant["id"], "trial":1, "status":"infra_error", "detail":repr(exc)})
    recent = rows[-3:]
    if any(r["status"] == "infra_error" for r in recent):
        continue
    control, positive, near = recent
    assert len({item["initial_db_sha256"] for item in recent}) == 1
    assert {k:v for k,v in positive["final_order"].items() if k != "cancel_reason"} == {k:v for k,v in near["final_order"].items() if k != "cancel_reason"}
assert len(rows) == contract["global_budget"]["trial_slots"]
with (HERE / "results.json").open("w") as f:
    json.dump({"contract_sha256":contract_sha,"runtime_seconds_excl_dep_setup":time.monotonic()-start,"rows":rows},f,indent=2)
    f.write("\n")
for row in rows:
    if row["status"] == "infra_error":
        print(row["case"],row["variant"],row["status"],row["detail"])
    else:
        print(row["case"],row["variant"],row["official_reward"]["reward"],row["final_order"]["status"],row["final_order"]["cancel_reason"],row["refund_records_added"],sum(t["error"] for t in row["tool_summary"]))
if any(r["status"] == "infra_error" for r in rows):
    raise SystemExit(1)
