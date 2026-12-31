import json
import sys

from .oracle import VerifierOracle


def send(message: dict) -> None:
    sys.stdout.write(json.dumps(message, sort_keys=True) + "\n")
    sys.stdout.flush()


def main() -> int:
    try:
        init = json.loads(sys.stdin.readline())
        oracle = VerifierOracle(
            init["verifier_id"],
            bytes.fromhex(init["key_hex"]),
            init.get("config", {}),
        )
        send({"type": "ready", "verifier_id": oracle.verifier_id})
        for line in sys.stdin:
            try:
                request = json.loads(line)
                request_type = request.get("type")
                if request_type == "continuity":
                    send(oracle.evaluate(request))
                elif request_type == "epoch_update":
                    send(oracle.rotate_epoch(request))
                elif request_type == "revoke_agent":
                    send(oracle.revoke_agent(request))
                elif request_type == "fault_inject":
                    send(oracle.inject_fault(request.get("mode", "state_corruption")))
                elif request_type == "export":
                    send({"type": "oracle_state", **oracle.export()})
                elif request_type == "shutdown":
                    send({"type": "stopped", "verifier_id": oracle.verifier_id})
                    return 0
                else:
                    send({"type": "error", "error": "unknown_request_type"})
            except Exception as error:
                send({"type": "error", "error": str(error)})
    except Exception as error:
        send({"type": "error", "error": str(error)})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
