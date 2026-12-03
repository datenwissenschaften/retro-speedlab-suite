from retrospeedlab.backend.engagement.settings import ENGAGEMENT

SWITCHED_OFF = ENGAGEMENT.model_copy(
    update={
        "switches": ENGAGEMENT.switches.model_copy(update=dict.fromkeys(type(ENGAGEMENT.switches).model_fields, False))
    }
)
