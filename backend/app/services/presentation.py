"""Plain-language labels for the existing, persisted TrendSense result contract."""

MOVEMENT = {
    "UP": "Up (expected to rise)",
    "STABLE": "Stable (expected to stay steady)",
    "DOWN": "Down (expected to fall)",
    "UNAVAILABLE": "No clear outlook",
    "UNKNOWN": "No clear outlook",
}

PHASE = {
    "INTRO": ("Introduction stage", "The trend is beginning to attract attention."),
    "INTRODUCTION": ("Introduction stage", "The trend is beginning to attract attention."),
    "EMERGING": ("Introduction stage", "The trend is beginning to attract attention."),
    "GROWTH": ("Growth stage", "Recent search interest has been moving upward."),
    "PEAK": ("Peak stage", "Interest is high and may be starting to level off."),
    "MATURE": ("Mature stage", "The trend has reached a more established stage."),
    "MATURITY": ("Mature stage", "The trend has reached a more established stage."),
    "DECLINE": ("Decline stage", "Recent search interest has been moving downward."),
    "STABLE": ("Steady stage", "Recent search interest has stayed fairly consistent; this alone does not confirm market maturity."),
    "UNKNOWN": ("Stage not available", "There is not enough reliable history to identify the trend's current stage."),
}

AUTHENTICITY = {
    "UNVERIFIED": "Not independently verified",
    "UNKNOWN": "Not enough evidence to assess",
    "GENUINE": "Consistent signals found",
    "LIKELY_GENUINE": "Mostly consistent signals found",
    "SUSPICIOUS": "Mixed signals found",
    "ARTIFICIAL_HYPE": "Possible artificial activity",
}

DECISION = {
    "INVEST": "Consider a small trial",
    "WAIT": "Keep watching",
    "AVOID": "Lower the priority",
}


def plain_decision(value: str | None) -> str:
    return DECISION.get(str(value or "").upper(), "No overall suggestion available")


def plain_result(result: dict) -> dict:
    level = str(result.get("authenticity_level") or "UNVERIFIED").upper()
    if level in {"UNVERIFIED", "UNKNOWN"}:
        authenticity_note = (
            "TrendSense cannot confirm whether the attention is genuine. It does not have verified examples "
            "of manipulated trends to compare against. This does not mean the trend is fake."
        )
    elif level == "GENUINE":
        authenticity_note = "Several available sources show consistent signals. This is not proof that all attention is genuine."
    elif level == "LIKELY_GENUINE":
        authenticity_note = "The available signals are mostly consistent, but some attention may be short-lived."
    elif level == "ARTIFICIAL_HYPE":
        authenticity_note = "The available signals show a pattern that may indicate an artificial spike. Review the listed sources before acting."
    else:
        authenticity_note = "Available sources give mixed signals, so treat this assessment with care."

    phase_key = str(result.get("phase") or result.get("lifecycle_phase") or result.get("lifecycle_stage") or "UNKNOWN").upper()
    phase_name, phase_note = PHASE.get(phase_key, PHASE["UNKNOWN"])
    movement_key = str(result.get("ml_predicted_direction") or "UNAVAILABLE").upper()
    movement = MOVEMENT.get(movement_key, MOVEMENT["UNAVAILABLE"])
    action_key = str(result.get("decision") or "").upper()
    action = DECISION.get(action_key, "No suggestion available")
    decision = f"{action_key} — {action}" if action_key in DECISION else action
    if movement_key == "UP":
        outlook_note = "Search interest is forecast to increase over the selected outlook period."
    elif movement_key == "DOWN":
        outlook_note = "Search interest is forecast to decrease over the selected outlook period."
    elif movement_key == "STABLE":
        outlook_note = "Search interest is forecast to remain within its recent range."
    else:
        outlook_note = "The available history was not enough to make a dependable forecast."
    if action_key == "INVEST":
        action_note = "The signals support considering a small, cautious trial. They do not guarantee sales or profit."
    elif action_key == "AVOID":
        action_note = "Current signals support giving this trend lower priority for now."
    elif movement_key == "UNAVAILABLE":
        action_note = "Wait for better data before making a decision."
    else:
        action_note = "The signals do not point strongly enough in one direction, so continue monitoring."

    domains = result.get("publisher_domains") or []
    if domains:
        source_note = f"The review included information from {len(set(domains))} publisher sites. Source variety alone does not prove authenticity."
    else:
        source_note = "No publisher-site count was available for this result."

    return {
        "keyword": str(result.get("keyword") or "Trend"),
        "movement": movement,
        "movement_note": outlook_note,
        "phase": phase_name,
        "phase_note": phase_note,
        "authenticity": AUTHENTICITY.get(level, AUTHENTICITY["UNVERIFIED"]),
        "authenticity_note": authenticity_note,
        "authenticity_source_note": source_note,
        "recommendation": action,
        "decision": decision,
        "decision_code": action_key if action_key in DECISION else None,
        "recommendation_note": action_note,
        "predicted_interest": result.get("predicted_interest"),
        "interest_unit": "Google search-interest index (0 to 100)",
        "explanation": f"{outlook_note} {phase_note} {action_note}",
        "evidence_count": result.get("evidence_count", 0),
        "target_date": result.get("target_date"),
    }
