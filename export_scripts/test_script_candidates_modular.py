import unittest

from script_candidates import (
    camel_to_upper_snake,
    classify_special_text_asm_runtime,
    extract_label_blocks,
)


class ScriptCandidatesModularTest(unittest.TestCase):
    def test_asm_parser_helpers_exported_from_package(self):
        self.assertEqual(camel_to_upper_snake("Route15Gate1F"), "ROUTE_15_GATE_1_F")
        blocks = extract_label_blocks("Foo:\n\ttext_asm\n\tret\nBar:\n\tret\n")
        self.assertEqual([b["label"] for b in blocks], ["Foo", "Bar"])

    def test_classifies_trainer_trampoline_elevator_guard_and_starter_blocks(self):
        trainer = classify_special_text_asm_runtime(
            "Route15",
            "Route15Beauty1Text",
            "Route15Beauty1Text:\n\ttext_asm\n\tld hl, Route15TrainerHeader4\n\tjr Route15TalkToTrainer\n",
        )
        self.assertIsNotNone(trainer)
        self.assertEqual(trainer[0], "trainer_battle_runtime_v1")

        elevator = classify_special_text_asm_runtime(
            "CeladonMartElevator",
            "CeladonMartElevatorText",
            "CeladonMartElevatorText:\n\ttext_asm\n\tcall CeladonMartElevatorCopyWarpMapsScript\n\tpredef DisplayElevatorFloorMenu\n",
        )
        self.assertEqual(elevator[0], "elevator_menu_runtime_v1")

        guard = classify_special_text_asm_runtime(
            "Route23",
            "Route23Guard1Text",
            "Route23Guard1Text:\n\ttext_asm\n\tcall Route23CheckForBadgeScript\n",
        )
        self.assertEqual(guard[0], "gatekeeper_guard_runtime_v1")

        starter = classify_special_text_asm_runtime(
            "OaksLab",
            "OaksLabBulbasaurPokeBallText",
            "OaksLabBulbasaurPokeBallText:\n\ttext_asm\n\tld a, STARTER1\n",
        )
        self.assertEqual(starter[0], "oak_intro_runtime_v1")

        # Game Designer Pokedex diploma remains an explicit review diagnostic
        self.assertIsNone(
            classify_special_text_asm_runtime(
                "CeladonMansion3F",
                "CeladonMansion3FGameDesignerText",
                "CeladonMansion3FGameDesignerText:\n\ttext_asm\n\tld hl, wPokedexOwned\n",
            )
        )


if __name__ == "__main__":
    unittest.main()
