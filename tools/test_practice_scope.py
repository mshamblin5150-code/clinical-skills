"""Exercise the scope veto without a publisher fixture or model."""

import unittest

from practice_scope import absent_context, contradicts_context


class PracticeScopeTests(unittest.TestCase):
    def test_screening_target_is_not_a_preexisting_condition(self):
        absent = absent_context("The fixture has no known porosity. Is routine inspection appropriate?")
        self.assertFalse(contradicts_context(absent, "Screen fixtures older than five years for porosity."))
        self.assertFalse(contradicts_context(absent, "Testing for porosity"))
        self.assertTrue(contradicts_context(absent, "Screen for porosity in fixtures with porosity."))
        self.assertTrue(contradicts_context(absent, "For fixtures that test positive for porosity, use the violet tray."))

    def test_absent_scope_still_excludes_management_rules_and_preserves_an_explicit_negative(self):
        absent = absent_context("The fixture has no leak. What action applies routinely?")
        self.assertTrue(contradicts_context(absent, "Guide for Leak Management"))
        self.assertTrue(contradicts_context(absent, "For fixtures with a leak, skip the calibration step."))
        self.assertFalse(contradicts_context(absent, "For fixtures without a leak, perform the calibration step."))
