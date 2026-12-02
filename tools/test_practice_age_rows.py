import unittest

from practice_age_rows import AgeInterval, age_rule, question_age, select_age_row


class SourceAgeRows(unittest.TestCase):
    rows = """Population | Recommendation | Grade
Adults aged 40 to 49 years | First protocol. | B
Adults aged 50 to 59 years | Second protocol. | A
Adults 60 years or older | Third protocol. | I"""

    def test_closed_intervals_and_open_upper_end(self):
        for age, grade in [(39,None),(40,"B"),(49,"B"),(50,"A"),(59,"A"),(60,"I"),(61,"I")]:
            with self.subTest(age=age):
                row = select_age_row(f"For a {age}-year-old adult, which grade applies?", self.rows)
                self.assertEqual(row.rsplit("|",1)[-1].strip() if row else None, grade)

    def test_multiple_ages_or_overlapping_rows_leave_original_ranking_alone(self):
        self.assertIsNone(select_age_row("At 45 years old vs 55 years old?", self.rows))
        self.assertIsNone(select_age_row("Which grade at 45 years old?", self.rows + "\nAdults aged 42 to 46 years | Alternative. | D"))

    def test_non_age_number_cannot_pick_a_row(self):
        self.assertIsNone(select_age_row("A person weighing 50 kg has symptoms.", self.rows))

    def test_non_age_thresholds_and_family_history_are_not_patient_age(self):
        self.assertEqual(question_age("A patient aged 76 takes at least 20 mg daily."), AgeInterval(76, 76))
        self.assertEqual(question_age("The patient's age is 76 and vaccination history is unknown."), AgeInterval(76, 76))
        self.assertIsNone(question_age("The patient's mother had onset at age 73."))
        self.assertEqual(question_age("The patient is 76 years old. Her mother had onset at age 73."), AgeInterval(76, 76))
        self.assertIsNone(question_age("A patient is 74.5 years old."))

    def test_ranges_respect_both_ends_of_labeled_grade_rows(self):
        self.assertIn("First protocol", select_age_row("Age between 40 and 49.", self.rows) or "")
        self.assertIn("Second protocol", select_age_row("Age from 50 to 59.", self.rows) or "")
        self.assertIsNone(select_age_row("Age from 49 to 50.", self.rows))

    def test_prose_thresholds_preserve_inclusive_and_exclusive_bounds(self):
        for text, expected in (
            ("For adults under 75 years, use queue A.", AgeInterval(0, 74)),
            ("For patients no older than 75 years, use queue A.", AgeInterval(0, 75)),
            ("For adults older than 75, use queue B.", AgeInterval(76, 999)),
            ("For adults age 75 and older, use queue B.", AgeInterval(75, 999)),
        ):
            with self.subTest(text=text):
                rule = age_rule(text)
                self.assertIsNotNone(rule)
                self.assertEqual(rule[0] if rule else None, expected)
