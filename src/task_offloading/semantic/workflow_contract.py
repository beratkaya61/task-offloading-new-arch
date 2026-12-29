"""Finite semantic contract for the initial chain-workflow experiment."""

from dataclasses import dataclass, replace
from enum import StrEnum

from task_offloading.domain import ExecutionTier, TaskRequirements
from task_offloading.sim.workflow import StageKind, Workflow


class ContractStatus(StrEnum):
    SUPPORTED = "supported"
    UNKNOWN = "unknown"
    CONFLICT = "conflict"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class WorkflowIntent:
    status: ContractStatus
    stage_plan: tuple[StageKind, ...] = ()
    base_tiers: frozenset[ExecutionTier] = frozenset()
    verified_tiers: frozenset[ExecutionTier] = frozenset()
    verification_required: bool = False
    deadline_s: float | None = None
    min_success_probability: float | None = None
    min_accuracy: float | None = None
    evidence: tuple[str, ...] = ()

    @classmethod
    def from_prediction(cls, payload: object) -> "WorkflowIntent":
        """Decode the strict JSON schema used by the workflow Qwen adapter."""
        if not isinstance(payload, dict):
            raise ValueError("workflow prediction must be a JSON object")
        status = ContractStatus(payload.get("status"))
        deadline = payload.get("deadline_ms")
        if type(deadline) is not int or deadline <= 0:
            raise ValueError("deadline_ms must be a positive integer")
        if status is not ContractStatus.SUPPORTED:
            if set(payload) != {"status", "deadline_ms"}:
                raise ValueError("abstention contract contains unexpected fields")
            return cls(status, deadline_s=deadline / 1000)
        fields = {
            "status", "deadline_ms", "stage_plan", "base_tiers",
            "verified_tiers", "verification_required",
        }
        if set(payload) != fields or type(payload["verification_required"]) is not bool:
            raise ValueError("invalid supported contract fields")
        for field in ("stage_plan", "base_tiers", "verified_tiers"):
            values = payload[field]
            if not isinstance(values, list) or not values or any(
                not isinstance(value, str) for value in values
            ):
                raise ValueError(f"{field} must be a nonempty string list")
            if len(values) != len(set(values)):
                raise ValueError(f"duplicate entries in {field}")
        return cls(
            status,
            tuple(StageKind(value) for value in payload["stage_plan"]),
            frozenset(ExecutionTier(value) for value in payload["base_tiers"]),
            frozenset(ExecutionTier(value) for value in payload["verified_tiers"]),
            payload["verification_required"],
            deadline / 1000,
        )

    def compile(self, physical_template: Workflow, text: str) -> Workflow:
        """Bind language requirements to the supplied physical stage workloads.

        Unknown, conflicting and unsupported contracts require abstention;
        the scheduler must never turn these into a broader permission.
        """
        if self.status is not ContractStatus.SUPPORTED:
            raise ValueError(f"contract needs review: {self.status}")
        if not self.evidence or any(
            not span or span not in text for span in self.evidence
        ):
            raise ValueError("evidence must be present verbatim in the request")
        return self.bind_for_evaluation(physical_template)

    def bind_for_evaluation(self, physical_template: Workflow) -> Workflow:
        """Bind a structurally validated prediction in an offline simulation.

        The saved Qwen adapter has no evidence-span field. This path measures
        predicted contracts against independently held reference permissions.
        Production text compilation still requires evidence.
        """
        if self.status is not ContractStatus.SUPPORTED:
            raise ValueError(f"contract needs review: {self.status}")
        if self.stage_plan != tuple(stage.kind for stage in physical_template.stages):
            raise ValueError("extracted stages do not match the execution template")
        expanded = self.verified_tiers != self.base_tiers
        if expanded != self.verification_required:
            raise ValueError(
                "permission expansion must have an explicit verification condition"
            )
        if self.deadline_s is None:
            raise ValueError("initial workflow prototype requires a finite deadline")
        TaskRequirements(
            allowed_tiers=self.base_tiers,
            max_latency_s=self.deadline_s,
            min_success_probability=self.min_success_probability,
            min_accuracy=self.min_accuracy,
        )
        final = replace(
            physical_template.stages[-1],
            base_tiers=self.base_tiers,
            verified_tiers=self.verified_tiers,
        )
        return replace(
            physical_template,
            stages=(*physical_template.stages[:-1], final),
            deadline_s=self.deadline_s,
            min_success_probability=self.min_success_probability,
            min_accuracy=self.min_accuracy,
        )
