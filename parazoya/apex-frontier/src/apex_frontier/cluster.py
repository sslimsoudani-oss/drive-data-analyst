import hmac
import json
import os
import select
import subprocess
import sys
from pathlib import Path

from .common import canonical_json, hmac_text, sha256_text


class VerifierUnavailable(RuntimeError):
    pass


class VerifierProcess:
    def __init__(self, verifier_id: str, key: bytes, config: dict, src_path: Path):
        self.verifier_id = verifier_id
        self.key = key
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(src_path)
        self.process = subprocess.Popen(
            [sys.executable, "-m", "apex_frontier.verifier_service"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            env=environment,
        )
        self.send({"type": "init", "verifier_id": verifier_id, "key_hex": key.hex(), "config": config})
        ready = self.receive(2.0)
        if ready.get("type") != "ready":
            raise VerifierUnavailable(f"verifier {verifier_id} failed initialization")

    def send(self, message: dict) -> None:
        if self.process.poll() is not None:
            raise VerifierUnavailable(f"verifier {self.verifier_id} is stopped")
        try:
            self.process.stdin.write(json.dumps(message, sort_keys=True) + "\n")
            self.process.stdin.flush()
        except (BrokenPipeError, OSError) as error:
            raise VerifierUnavailable(str(error)) from error

    def receive(self, timeout: float) -> dict:
        ready, _, _ = select.select([self.process.stdout], [], [], timeout)
        if not ready:
            raise VerifierUnavailable(f"verifier {self.verifier_id} timed out")
        line = self.process.stdout.readline()
        if not line:
            raise VerifierUnavailable(f"verifier {self.verifier_id} closed its output")
        return json.loads(line)

    def request(self, message: dict, timeout: float = 1.0) -> dict:
        self.send(message)
        response = self.receive(timeout)
        if response.get("type") == "error":
            raise VerifierUnavailable(response.get("error", "verifier error"))
        return response

    def _close_pipes(self) -> None:
        for stream in (self.process.stdin, self.process.stdout):
            if stream is not None:
                stream.close()

    def stop(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=1)
        self._close_pipes()

    def close(self) -> None:
        if self.process.poll() is None:
            try:
                self.request({"type": "shutdown"}, timeout=0.5)
                self.process.wait(timeout=1)
            except (VerifierUnavailable, subprocess.TimeoutExpired, BrokenPipeError):
                self.stop()
        else:
            self.process.wait(timeout=1)
        self._close_pipes()


class VerifierCluster:
    def __init__(self, count: int = 3, quorum: int = 2, config: dict | None = None, src_path: Path | None = None):
        self.count = count
        self.quorum = quorum
        self.config = config or {}
        self.src_path = src_path or Path(__file__).resolve().parent.parent
        self.processes = []
        self.history = []
        for index in range(count):
            verifier_id = f"verifier-{index + 1}"
            key = f"frontier-{verifier_id}-public-demo-key".encode("utf-8")
            self.processes.append(VerifierProcess(verifier_id, key, self.config, self.src_path))

    def _valid_decision(self, process: VerifierProcess, response: dict) -> bool:
        if response.get("verifier_id") != process.verifier_id:
            return False
        shared_keys = ["request_id", "allowed", "reasons", "authority_epoch", "tick", "trust_ceiling", "authority_level", "objective_status"]
        shared = {key: response.get(key) for key in shared_keys}
        decision_hash = sha256_text(canonical_json(shared))
        if not hmac.compare_digest(decision_hash, str(response.get("decision_hash", ""))):
            return False
        attestation_payload = {**shared, "decision_hash": decision_hash, "verifier_id": process.verifier_id}
        expected = hmac_text(process.key, canonical_json(attestation_payload))
        return hmac.compare_digest(expected, str(response.get("attestation", "")))

    def request_continuity(self, request: dict, timeout: float = 1.0) -> dict:
        responses = []
        unavailable = []
        for process in self.processes:
            try:
                response = process.request({**request, "type": "continuity"}, timeout=timeout)
                if self._valid_decision(process, response):
                    responses.append(response)
                else:
                    unavailable.append({"verifier_id": process.verifier_id, "error": "invalid_decision_hash_or_attestation"})
            except (VerifierUnavailable, BrokenPipeError, OSError) as error:
                unavailable.append({"verifier_id": process.verifier_id, "error": str(error)})
        groups = {}
        for response in responses:
            groups.setdefault(response.get("decision_hash"), []).append(response)
        allowed_groups = [group for group in groups.values() if group and group[0].get("allowed")]
        if allowed_groups and max(len(group) for group in allowed_groups) >= self.quorum:
            selected = max(allowed_groups, key=len)[0]
            result = {"allowed": True, "reasons": [], "quorum": len([r for r in responses if r.get("decision_hash") == selected.get("decision_hash")]), "responses": responses, "unavailable": unavailable}
        else:
            result = {"allowed": False, "reasons": ["continuity_quorum_not_reached"], "quorum": 0, "responses": responses, "unavailable": unavailable}
        self.history.append(result)
        return result

    def rotate_epoch(self, request: dict) -> dict:
        responses = []
        for process in self.processes:
            try:
                response = process.request({**request, "type": "epoch_update"})
                if self._valid_decision(process, response):
                    responses.append(response)
            except VerifierUnavailable:
                pass
        return {"allowed": len(responses) >= self.quorum, "responses": responses}

    def revoke_agent(self, request: dict) -> dict:
        responses = []
        for process in self.processes:
            try:
                response = process.request({**request, "type": "revoke_agent"})
                if self._valid_decision(process, response):
                    responses.append(response)
            except VerifierUnavailable:
                pass
        return {"allowed": len(responses) >= self.quorum, "responses": responses}

    def fault_inject(self, verifier_id: str, mode: str) -> None:
        process = next(item for item in self.processes if item.verifier_id == verifier_id)
        process.request({"type": "fault_inject", "mode": mode})

    def stop_verifier(self, verifier_id: str) -> None:
        process = next(item for item in self.processes if item.verifier_id == verifier_id)
        process.stop()

    def available_count(self) -> int:
        return sum(process.process.poll() is None for process in self.processes)

    def close(self) -> None:
        for process in self.processes:
            process.close()

    def export(self) -> dict:
        return {"count": self.count, "quorum": self.quorum, "available": self.available_count(), "history": self.history}
