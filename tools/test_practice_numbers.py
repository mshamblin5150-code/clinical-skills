import unittest
from practice_numbers import comparisons, elapsed_below_minimum, elapsed_rule_scope


class SourceComparisons(unittest.TestCase):
    def test_two_simultaneous_tests_can_fall_on_opposite_sides(self):
        source = "Signal ratio must be at least 8 percent and pigment density must be at least 33 mg/dL."
        q = "Signal ratio of 8% and pigment density of 32 mg/dL were recorded. Which rule applies?"
        facts = comparisons(q, source)
        self.assertEqual(len(facts), 2)
        self.assertIn("8 >= 8 is true", facts[0])
        self.assertIn("32 >= 33 is false", facts[1])

    def test_strict_equality_and_decimal_cutoff(self):
        self.assertIn("3.50 > 3.5 is false", comparisons("Signal rise of 3.50%.",
                      "Signal rise greater than 3.5 percent.")[0])

    def test_wrong_unit_different_quantity_and_nonpoint_values_are_skipped(self):
        source = "Pigment density must be at least 33 mg/dL."
        for question in ("Pigment density of 32 mmol/L.", "Pressure 32 mg/dL.",
                         "Pigment density below 32 mg/dL.", "Pigment density between 32 and 34 mg/dL."):
            self.assertEqual(comparisons(question, source), [])

    def test_no_implicit_pairing_or_conversion(self):
        self.assertEqual(comparisons("Marker 12 mg/dL and marker 11 mg/dL.", "Marker at least 12 mg/dL."), [])

    def test_elapsed_threshold_parses_compound_numerals_without_matching_the_suffix(self):
        min_ten = "Renew once the latest inspection is at least ten years old."
        min_thirty = "Renew once the latest inspection is at least thirty years old."
        for amount in ("twenty-seven", "twenty seven", "twenty‑seven"):
            with self.subTest(amount=amount):
                question = f"The latest inspection was {amount} years ago."
                self.assertIsNone(elapsed_below_minimum(question, min_ten))
                self.assertIn("27 years is less than 30 years", elapsed_below_minimum(question, min_thirty) or "")

    def test_elapsed_threshold_refuses_uncertain_or_different_events(self):
        rule = "Renew once the latest pressure inspection is at least ten years old."
        controls = [
            "The latest pressure inspection was approximately seven years ago.",
            "The latest pressure inspection was seven years ago, possibly.",
            "The latest pressure inspection was between five and seven years ago.",
            "The latest pressure inspection was five or seven years ago.",
            "The latest pressure inspection was not seven years ago.",
            "The latest pressure inspection wasn't seven years ago.",
            "The latest pressure inspection might have been seven years ago.",
            "The latest pressure inspection was near seven years ago.",
            "There was no pressure inspection seven years ago.",
            "The latest pressure inspection was one hundred twenty seven years ago.",
            "The most recent inspection was seven years ago.",
            "The latest gas inspection was seven years ago.",
            "The latest pressure inspection was seven months ago.",
        ]
        for question in controls:
            with self.subTest(question=question):
                self.assertIsNone(elapsed_below_minimum(question, rule))
        self.assertIn("7 years is less than 10 years", elapsed_below_minimum(
            "The latest pressure inspection was seven years ago.", rule) or "")

    def test_scope_isolation_preserves_other_prerequisites(self):
        self.assertEqual(elapsed_rule_scope("For licensed operators, renew once the last inspection is at least ten years old."),
                         "For licensed operators")
        for rule in (
            "For licensed operators, renew if active once the last inspection is at least ten years old.",
            "For licensed operators, renew once the last inspection is at least ten years old unless suspended.",
            "For licensed operators, renew once the operator is active and the last inspection is at least ten years old.",
        ):
            with self.subTest(rule=rule):
                self.assertIsNone(elapsed_rule_scope(rule))
