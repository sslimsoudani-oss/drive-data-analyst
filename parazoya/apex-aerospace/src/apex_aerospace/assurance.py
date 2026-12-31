from enum import Enum


class AssuranceStatus(str, Enum):
    VERIFIED = "VERIFIED"
    HYPOTHESIS = "HYPOTHESIS"
    UNKNOWN = "UNKNOWN"
    BLOCKED = "BLOCKED"
    RECOVERY_PENDING = "RECOVERY_PENDING"
    RECOVERY_VERIFIED = "RECOVERY_VERIFIED"


def status_value(status) -> str:
    return status.value if isinstance(status, AssuranceStatus) else str(status)
