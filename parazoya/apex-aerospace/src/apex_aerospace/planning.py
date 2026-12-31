class MissionPlanner:
    def plan(self, tasks: list[dict]) -> list[dict]:
        by_id = {task["task_id"]: task for task in tasks}
        if len(by_id) != len(tasks):
            raise ValueError("duplicate task identifier")
        planned = []
        visiting = set()
        visited = set()

        def visit(task_id: str) -> None:
            if task_id in visited:
                return
            if task_id in visiting:
                raise ValueError("task dependency cycle")
            if task_id not in by_id:
                raise ValueError(f"missing task: {task_id}")
            visiting.add(task_id)
            for dependency in by_id[task_id].get("depends_on", []):
                visit(dependency)
            visiting.remove(task_id)
            visited.add(task_id)
            planned.append(by_id[task_id])

        for task_id in sorted(by_id):
            visit(task_id)
        return planned

    def remaining(self, tasks: list[dict], completed: list[str]) -> list[dict]:
        completed_set = set(completed)
        return [task for task in tasks if task["task_id"] not in completed_set and set(task.get("depends_on", [])).issubset(completed_set)]


class ConflictResolver:
    def resolve(self, recommendations: list[dict]) -> dict:
        if not recommendations:
            return {"status": "BLOCKED", "reasons": ["no_recommendations"]}
        actions = {recommendation["action"] for recommendation in recommendations}
        if len(actions) == 1:
            selected = min(recommendations, key=lambda recommendation: recommendation["risk"])
            status = "VERIFIED" if all(item["evidence_status"] == "VERIFIED" for item in recommendations) else "HYPOTHESIS"
            return {"status": status, "selected": selected, "reasons": ["consensus_action"]}
        verified = [recommendation for recommendation in recommendations if recommendation["evidence_status"] == "VERIFIED"]
        if len(verified) == 1 and len(verified) != len(recommendations):
            return {"status": "VERIFIED", "selected": verified[0], "reasons": ["verified_evidence_preferred"]}
        return {"status": "BLOCKED", "selected": None, "reasons": ["unresolved_cross_agent_contradiction"]}


class RiskAdaptiveExecutionController:
    def evaluate(self, task: dict, assessment: dict, state: dict) -> dict:
        uncertainty = float(assessment.get("uncertainty", 0))
        resource_pressure = 0.25 if state["power"] < 20 else 0.0
        communication_pressure = 0.2 if task.get("requires_comm") and not state["communication"] else 0.0
        risk_score = min(1.0, uncertainty + resource_pressure + communication_pressure)
        if risk_score >= 0.9:
            return {"status": "BLOCKED", "risk_score": risk_score, "reasons": ["risk_envelope_exceeded"]}
        return {
            "status": "VERIFIED",
            "risk_score": risk_score,
            "mode": "DEGRADED" if risk_score >= 0.25 else "NOMINAL",
            "reasons": [],
        }
