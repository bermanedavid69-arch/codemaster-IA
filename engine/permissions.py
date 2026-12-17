from enum import Enum


class RiskLevel(str, Enum):
    READ = "read"
    REVERSIBLE = "reversible"
    SENSITIVE = "sensitive"
    DESTRUCTIVE = "destructive"
    FORBIDDEN = "forbidden"


def requires_confirmation(risk: RiskLevel) -> bool:
    return risk in {RiskLevel.SENSITIVE, RiskLevel.DESTRUCTIVE}


def may_execute_automatically(risk: RiskLevel) -> bool:
    return risk == RiskLevel.READ


def describe_policy() -> dict:
    return {
        "read": "Lecture limitée dans le workspace autorisé.",
        "reversible": "Prévisualisation et sauvegarde requises avant modification.",
        "sensitive": "Confirmation explicite requise avant exécution.",
        "destructive": "Confirmation renforcée requise ; refus si la cible est ambiguë.",
        "forbidden": "Exécution interdite.",
        "model_has_direct_system_access": False,
        "model_can_execute_system_actions_without_approval": False,
        "windows_agent_actions_require_individual_approval": True,
        "approval_tokens_are_single_use": True
    }
