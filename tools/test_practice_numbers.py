import unittest
from practice_numbers import comparisons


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
