import copy


class FaultError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class MissionTwin:
    def __init__(self, initial_state: dict):
        self.state = copy.deepcopy(initial_state)

    def snapshot(self) -> dict:
        return copy.deepcopy(self.state)

    def restore(self, state: dict) -> None:
        self.state = copy.deepcopy(state)

    def execute(self, task: dict) -> dict:
        agent = task["agent"]
        if self.state["agents"].get(agent) != "HEALTHY":
            raise FaultError("agent_unavailable")
        if task.get("requires_comm") and not self.state["communication"]:
            raise FaultError("communication_lost")
        if self.state["power"] < task["power_cost"] or self.state["data"] < task["data_cost"]:
            raise FaultError("resource_exhausted")
        self.state["power"] -= task["power_cost"]
        self.state["data"] -= task["data_cost"]
        self.state["thermal"] += task["power_cost"] * 0.1
        self.state["completed_tasks"].append(task["task_id"])
        self.state["mode"] = "DEGRADED" if self.state["power"] < 20 else "NOMINAL"
        return {
            "task_id": task["task_id"],
            "agent": agent,
            "action": task["action"],
            "power": self.state["power"],
            "data": self.state["data"],
            "mode": self.state["mode"],
        }

    def safe_hold(self) -> None:
        self.state["mode"] = "SAFE_HOLD"

    def inject_fault(self, fault: str, agent: str | None = None) -> None:
        if fault == "communication_loss":
            self.state["communication"] = False
            self.state["mode"] = "DEGRADED"
        elif fault == "agent_failure":
            if agent is None:
                raise ValueError("agent is required")
            self.state["agents"][agent] = "FAILED"
        elif fault == "resource_exhaustion":
            self.state["power"] = 0
            self.state["mode"] = "DEGRADED"
        elif fault == "sensor_uncertainty":
            self.state["sensor_uncertainty"] = 0.9
            self.state["mode"] = "DEGRADED"
        else:
            raise ValueError(f"unknown fault: {fault}")
