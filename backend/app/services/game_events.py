from app.schemas.platform import GameEventEffect


def rewards_for_correct(level: int, subject: str, unlocked: list[str]) -> list[GameEventEffect]:
    rewards = [
        GameEventEffect(
            event_type="speed_boost",
            severity="medium",
            message="Correct answer — your trail speed increases.",
            duration_seconds=0,
        ),
        GameEventEffect(
            event_type="path_unlocked",
            severity="low",
            message="A new forest pathway opens ahead.",
            duration_seconds=0,
        ),
    ]
    if level >= 6:
        rewards.append(
            GameEventEffect(
                event_type="river_access",
                severity="medium",
                message="River crossing markers are now visible.",
                duration_seconds=0,
            )
        )
    if "boat_pass" in unlocked:
        rewards.append(
            GameEventEffect(
                event_type="boat_unlocked",
                severity="high",
                message="Boat navigation unlocked for stream crossings.",
                duration_seconds=0,
            )
        )
    if "flying_carpet" in unlocked or level >= 8:
        rewards.append(
            GameEventEffect(
                event_type="flying_carpet",
                severity="high",
                message="Flying carpet route available for advanced learners.",
                duration_seconds=0,
            )
        )
    if subject.casefold() == "science" and level >= 5:
        rewards.append(
            GameEventEffect(
                event_type="shield_ready",
                severity="medium",
                message="Animal shield can be activated against wildlife.",
                duration_seconds=0,
            )
        )
    return rewards


def hazards_for_incorrect(level: int, subject: str) -> list[GameEventEffect]:
    hazards = [
        GameEventEffect(
            event_type="movement_delay",
            severity="medium",
            message="Wrong answer — movement slows through the undergrowth.",
            duration_seconds=8,
        ),
        GameEventEffect(
            event_type="wildlife_attack",
            severity="high",
            message="Wildlife stirs in the fog. Dynazor birds circle overhead.",
            duration_seconds=12,
        ),
    ]
    if level >= 6:
        hazards.append(
            GameEventEffect(
                event_type="river_hazard",
                severity="medium",
                message="The stream rises — boat boarding is temporarily locked.",
                duration_seconds=10,
            )
        )
    if level >= 8:
        hazards.append(
            GameEventEffect(
                event_type="storm",
                severity="high",
                message="A forest storm reduces visibility and navigation accuracy.",
                duration_seconds=15,
            )
        )
    hazards.append(
        GameEventEffect(
            event_type="puzzle_lock",
            severity="low",
            message=f"The {subject} puzzle remains locked until you retry.",
            duration_seconds=0,
        )
    )
    return hazards
