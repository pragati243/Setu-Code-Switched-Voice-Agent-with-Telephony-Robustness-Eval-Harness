from enum import Enum


class RiskTier(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


_INTENT_TIERS = {
    "check_appointment_status": RiskTier.LOW,
    "general_query": RiskTier.LOW,
    "reschedule_appointment": RiskTier.MEDIUM,
    "cancel_appointment": RiskTier.HIGH,
}


def classify_risk(intent: str) -> RiskTier:
    return _INTENT_TIERS.get(intent, RiskTier.LOW)
