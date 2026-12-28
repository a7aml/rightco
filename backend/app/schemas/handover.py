from typing import Literal

# When a person is needed. The app then shows a fixed text and a way to ask for help.
Handover = Literal["none", "distress", "danger", "professional_advice"]


def is_urgent(handover: Handover) -> bool:
    return handover in ("distress", "danger")
