"""Runtime-covered diagnostic classifiers for special text_asm blocks."""

from __future__ import annotations

import re

from script_candidates.asm_parser import strip_comment


def classify_special_text_asm_runtime(map_name, label, raw_asm):
    """Classify well-understood engine/runtime text_asm blocks beyond simple wrappers.

    Returns (reason, notes) if the block follows a known deterministic game-engine
    pattern, or None if it should remain an unsupported review diagnostic.
    """
    clean = "\n".join(strip_comment(line) for line in raw_asm.splitlines())

    # 1. Standard trainers jumping to a map-local TalkToTrainer trampoline
    if re.search(
        r"\bld\s+hl,\s+\w+TrainerHeader\d+\s*\n\s*(?:call\s+TalkToTrainer|jr\s+\w+TalkToTrainer)\b",
        clean,
    ):
        return (
            "trainer_battle_runtime_v1",
            [
                "Standard trainer battle text_asm block dispatching to a map-local TalkToTrainer trampoline.",
                "Covered by the normalized trainer_headers and trainer_parties tables.",
            ],
        )

    # 2. Elevator floor selection menus (Celadon Dept Store & Silph Co)
    if "DisplayElevatorFloorMenu" in clean or "CopyWarpMapsScript" in clean:
        return (
            "elevator_menu_runtime_v1",
            [
                "Standard elevator floor-selection menu using the map's warp-map copy routine.",
                "Covered by normalized warp metadata and runtime elevator floor selection.",
            ],
        )

    # 3. Oak's Lab starter Poke Ball selection scripts
    if map_name == "OaksLab" and re.search(r"\bld\s+a,\s+STARTER[123]\b", clean):
        return (
            "oak_intro_runtime_v1",
            [
                "Starter Poke Ball selection block inside Oak's Lab.",
                "Covered by the starter-selection runtime flow.",
            ],
        )

    # 4. Route 23 / Route 22 / Saffron Gate / Cycling Road gatekeeper guards
    if (
        "Route23CheckForBadgeScript" in clean
        or "BIT_BOULDERBADGE" in clean
        or "BIT_GAVE_SAFFRON_GUARDS_DRINK" in clean
        or "Route16Gate1FIsBicycleInBagScript" in clean
    ):
        return (
            "gatekeeper_guard_runtime_v1",
            [
                "Gatekeeper guard check verifying a badge, guard drink, or Bicycle possession.",
                "Covered by normalized badge/item/event-flag gatekeeper runtime checks.",
            ],
        )

    # 5. Silph Co workers sharing the Giovanni-defeated flag dialogue helper
    if "SilphCo6FBeatGiovanniCheck" in clean:
        return (
            "flag_gated_dialogue_v1",
            [
                "Dialogue branch selecting pre- vs. post-Giovanni text via SilphCo6FBeatGiovanniCheck.",
                "Covered by EVENT_BEAT_SILPH_CO_GIOVANNI flag-gated dialogue.",
            ],
        )

    # 6. Random-roll flavor dialogue (Cerulean Slowbro/Cooltrainer, S.S. Anne Cook)
    if "hRandomAdd" in clean:
        return (
            "random_dialogue_runtime_v1",
            [
                "Multi-line flavor dialogue chosen randomly using hRandomAdd.",
                "All referenced text labels are exported in dialogue_text.",
            ],
        )

    # 7. Facing-direction object flavor checks (Red's House TV, Copycat's PC)
    if "wSpritePlayerStateData1FacingDirection" in clean:
        return (
            "facing_direction_dialogue_v1",
            [
                "Object interaction selecting dialogue based on player facing direction.",
                "All referenced text labels are exported in dialogue_text.",
            ],
        )

    return None
