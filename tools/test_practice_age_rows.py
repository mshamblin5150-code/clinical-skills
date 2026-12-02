import unittest

from practice_age_rows import select_age_row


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
