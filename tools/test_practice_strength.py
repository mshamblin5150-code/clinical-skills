import unittest

from practice_strength import overstates_witness


class RecommendationStrength(unittest.TestCase):
    def test_discretion_does_not_establish_a_standing_requirement(self):
        self.assertTrue(overstates_witness("Which policy applies?", "Routine registration applies",
                                          "Guests may be registered at reception."))
        self.assertTrue(overstates_witness("Which policy applies?", "All participants must register",
                                          "Hosts may offer registration."))
        self.assertFalse(overstates_witness("Which policy applies?", "Registration may be offered",
                                           "Guests may be registered at reception."))

    def test_mixed_source_requires_scope_review(self):
        self.assertFalse(overstates_witness("Which policy applies?", "Registration is mandatory",
                                            "Adults must register, and guests may be registered."))

    def test_reverse_question_does_not_apply_positive_entailment(self):
        self.assertFalse(overstates_witness("Which policy is incorrect?", "Registration is required",
                                            "Guests may be registered."))
