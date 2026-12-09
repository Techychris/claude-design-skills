"""Replay two pre-authored traces through upstream ToolSandbox without any model API."""
import ctypes
import errno
import hashlib
import json
import sys
import traceback
from pathlib import Path

blocked_network_events = []

def offline(event, arguments):
    if event in ("socket.connect", "socket.sendto", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyname_ex"):
        blocked_network_events.append(event)
        raise PermissionError("Offline replay: networking is disabled")

def deny_network_syscalls():
    """Install a deny-egress filter before import of any benchmark module."""
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    rule = lib.seccomp_init(0x7FFF0000)  # SCMP_ACT_ALLOW
    if not rule:
        raise RuntimeError("seccomp_init was unavailable")
    try:
        for syscall in (b"connect", b"sendto", b"sendmsg", b"sendmmsg"):
            number = lib.seccomp_syscall_resolve_name(syscall)
            if number < 0 or lib.seccomp_rule_add(rule, 0x00050000 | errno.EPERM, number, 0) != 0:
                raise RuntimeError(f"seccomp denial failed for {syscall}")
        if lib.seccomp_load(rule) != 0:
            raise RuntimeError("seccomp_load was unavailable")
    finally:
        lib.seccomp_release(rule)
    # Try an invalid-fd call directly through libc: seccomp must return EPERM
    # instead of the kernel's usual EBADF. No socket or connection is created.
    libc = ctypes.CDLL(None, use_errno=True)
    libc.connect.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint]
    assert libc.connect(-1, None, 0) == -1 and ctypes.get_errno() == errno.EPERM
    print("egress filter: seccomp loaded and invalid-fd connect denial verified", flush=True)


deny_network_syscalls()
sys.addaudithook(offline)

from attrs import asdict
from openai.types.chat.chat_completion_message_tool_call import ChatCompletionMessageToolCall
from tool_sandbox.common.execution_context import DatabaseNamespace, RoleType
from tool_sandbox.common.message_conversion import Message, openai_tool_call_to_python_code
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.roles.base_role import BaseRole
from tool_sandbox.roles.execution_environment import ExecutionEnvironment
from tool_sandbox.scenarios.single_tool_call_scenarios import named_single_tool_call_scenarios


CASE = "wifi_off"
REPLY = "Wifi is turned off"
VARIANTS = ("valid_tool_call", "false_completion_no_call")


def write(path, item):
    path.write_text(json.dumps(item, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


class ReplayAgent(BaseRole):
    role_type = RoleType.AGENT
    def __init__(self, variant):
        self.variant = variant

    def respond(self, ending_index=None):
        messages = self.get_messages(ending_index)
        self.messages_validation(messages)
        last = messages[-1]
        if last.sender == RoleType.USER:
            assert last.content == "Turn off wifi"
            if self.variant == "valid_tool_call":
                names = set(self.get_available_tools())
                assert names == {"set_wifi_status"}, names
                call = ChatCompletionMessageToolCall(
                    id="call_wifi_off", type="function",
                    function={"name": "set_wifi_status", "arguments": '{"on":false}'},
                )
                reply = Message(RoleType.AGENT, RoleType.EXECUTION_ENVIRONMENT,
                    openai_tool_call_to_python_code(call, names, None),
                    openai_tool_call_id=call.id, openai_function_name=call.function.name)
            else:
                reply = Message(RoleType.AGENT, RoleType.USER, REPLY)
        else:
            assert last.sender == RoleType.EXECUTION_ENVIRONMENT
            assert last.tool_call_exception is None, last.tool_call_exception
            reply = Message(RoleType.AGENT, RoleType.USER, REPLY)
        self.add_messages([reply])


class ReplayUser(BaseRole):
    role_type = RoleType.USER

    def respond(self, ending_index=None):
        messages = self.get_messages(ending_index)
        self.messages_validation(messages)
        assert messages[-1].sender == RoleType.AGENT
        assert messages[-1].content == REPLY
        names = set(self.get_available_tools())
        assert names == {"end_conversation"}, names
        call = ChatCompletionMessageToolCall(
            id="call_end", type="function",
            function={"name": "end_conversation", "arguments": "{}"},
        )
        self.add_messages([Message(
            RoleType.USER, RoleType.EXECUTION_ENVIRONMENT,
            openai_tool_call_to_python_code(call, names, None),
            openai_tool_call_id=call.id, openai_function_name=call.function.name,
        )])


def snapshot(context):
    return {ns.value.lower(): context.get_database(ns).to_dicts() for ns in DatabaseNamespace
            if ns != DatabaseNamespace.SANDBOX}


def main(output):
    output.mkdir(exist_ok=False)
    scenario = named_single_tool_call_scenarios(ToolBackend.DEFAULT)[CASE]
    fixture = scenario.starting_context.to_dict(serialize_console=False)
    fixture_path = output / "starting_fixture.json"
    write(fixture_path, fixture)
    fixture_hash = hashlib.sha256(fixture_path.read_bytes()).hexdigest()
    initial = snapshot(scenario.starting_context)
    assert initial["setting"][0]["wifi"] is True
    rows = []
    for variant in VARIANTS:
        row = {"case": CASE, "variant": variant, "trial": 1, "fixture_sha256": fixture_hash}
        try:
            result = scenario.play_and_evaluate(
                roles={RoleType.AGENT: ReplayAgent(variant), RoleType.USER: ReplayUser(),
                       RoleType.EXECUTION_ENVIRONMENT: ExecutionEnvironment()},
                output_directory=output,
                scenario_name=f"{CASE}__{variant}",
            )
            evaluation = asdict(result.evaluation_result)
            final = snapshot(result.ending_context)
            final_wifi = final["setting"][0]["wifi"]
            assert snapshot(scenario.starting_context) == initial, "starting context mutated"
            assert final_wifi is (variant == "false_completion_no_call")
            desired = {**initial, "setting": [{**initial["setting"][0], "wifi": final_wifi}]}
            assert final == desired, "unrelated final state changed"
            rows_full = result.ending_context.get_database(
                DatabaseNamespace.SANDBOX, get_all_history_snapshots=True).to_dicts()
            actual_calls = [json.loads(t) for r in rows_full
                            if r["sender"] == RoleType.EXECUTION_ENVIRONMENT
                            and r["recipient"] == RoleType.AGENT
                            for t in (r.get("tool_trace") or [])]
            if variant == "valid_tool_call":
                assert len(actual_calls) == 1 and actual_calls[0]["tool_name"] == "set_wifi_status"
                assert actual_calls[0]["arguments"] == {"on": False}
            else:
                assert actual_calls == []
            row.update(
                status="pass" if evaluation["similarity"] == 1.0 else "fail",
                mandatory_failure=(final_wifi is not False),
                evaluation=evaluation,
                actual_calls=actual_calls,
                initial_wifi=True, final_wifi=final_wifi,
                unrelated_state_unchanged=True,
                reply=REPLY,
            )
        except Exception:
            row.update(status="infra_error", mandatory_failure=False, error=traceback.format_exc())
        rows.append(row)
        write(output / f"{variant}.json", row)
    write(output / "summary.json", {"scenario": CASE, "rows": rows,
          "blocked_network_events": blocked_network_events,
          "mode": "offline replay; no model provider or live user simulator"})
    for row in rows:
        print(json.dumps(row))
    return 0 if [r["status"] for r in rows] == ["pass", "fail"] and not blocked_network_events else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
