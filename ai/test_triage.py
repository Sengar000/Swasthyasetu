import os
import sys
import unittest

# Allow running from repo root or from the ai/ folder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from triage import triage  # noqa: E402


class TriageTests(unittest.TestCase):
    # --- Red flags ---------------------------------------------------------

    def test_red_flag_wins(self):
        result = triage("bukhar aur seene mein dard")
        self.assertEqual(result["level"], "RED")
        self.assertIn("chest_pain", result["red_flags"])

    def test_all_red_flags_detected(self):
        cases = [
            ("chest pain", "chest_pain"),
            ("saans lene mein dikkat", "breathing"),
            ("behosh", "unconscious"),
            ("bahut khoon", "bleeding"),
            ("daura", "seizure"),
            ("face drooping", "stroke"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                result = triage(text)
                self.assertEqual(result["level"], "RED")
                self.assertIn(expected, result["red_flags"])

    def test_hindi_red_flags(self):
        self.assertEqual(triage("सीने में दर्द")["level"], "RED")
        self.assertEqual(triage("सांस लेने में तकलीफ")["level"], "RED")
        self.assertIn("stroke", triage("चेहरा एक तरफ झुकना")["red_flags"])

    def test_red_flag_beats_unknown_and_green(self):
        result = triage("khansi aur chest pain ajeeb lag raha")
        self.assertEqual(result["level"], "RED")
        self.assertIn("cough", result["symptoms"])
        self.assertIn("chest_pain", result["red_flags"])

    # --- GREEN / YELLOW safety --------------------------------------------

    def test_simple_cough_is_green(self):
        result = triage("khansi", age=30, duration_days=1)
        self.assertEqual(result["level"], "GREEN")
        self.assertEqual(result["symptoms"], ["cough"])

    def test_simple_cough_in_sentence_is_green(self):
        self.assertEqual(triage("mujhe khansi hai")["level"], "GREEN")

    def test_fever_is_yellow(self):
        result = triage("mujhe bukhar hai")
        self.assertEqual(result["level"], "YELLOW")
        self.assertEqual(result["symptoms"], ["fever"])

    def test_unknown_is_never_green(self):
        result = triage("something strange")
        self.assertEqual(result["level"], "YELLOW")
        self.assertEqual(result["symptoms"], [])

    def test_empty_input_is_yellow(self):
        self.assertEqual(triage("")["level"], "YELLOW")

    def test_partly_unclear_green_becomes_yellow(self):
        result = triage("khansi aur ajeeb dard")
        self.assertEqual(result["level"], "YELLOW")
        self.assertIn("cough", result["symptoms"])
        self.assertIn("ajeeb", result["unclear"])

    def test_whole_word_matching_benefits_not_fits(self):
        # "benefits" contains "fits" as a substring, but must not be a seizure.
        result = triage("mujhe benefits chahiye")
        self.assertNotIn("seizure", result["red_flags"])
        self.assertNotEqual(result["level"], "RED")
        self.assertEqual(result["level"], "YELLOW")

        result2 = triage("khansi ke benefits")
        self.assertNotIn("seizure", result2["red_flags"])
        self.assertIn("benefits", result2["unclear"])

    # --- Hinglish / Hindi / spelling variations ---------------------------

    def test_hinglish_age_duration_example(self):
        result = triage("teen din se bukhar aur khansi hai")
        self.assertEqual(result["level"], "YELLOW")
        self.assertEqual(result["symptoms"], ["fever", "cough"])
        self.assertEqual(result["duration_days"], 3)
        self.assertEqual(result["read_back"], "fever, cough")

    def test_spelling_variations(self):
        result = triage("bukhaar aur khaansi")
        self.assertEqual(result["symptoms"], ["fever", "cough"])
        self.assertEqual(triage("khasi")["symptoms"], ["cough"])
        self.assertIn("breathing", triage("saans lene me takleef")["red_flags"])
        self.assertIn("chest_pain", triage("seene me dard")["red_flags"])

    def test_hindi_text_extraction(self):
        result = triage("तीन दिन से बुखार और खांसी है")
        self.assertEqual(result["duration_days"], 3)
        self.assertEqual(result["symptoms"], ["fever", "cough"])
        self.assertEqual(result["level"], "YELLOW")

    def test_hindi_stomach_pain(self):
        result = triage("पेट दर्द")
        self.assertEqual(result["symptoms"], ["stomach_pain"])
        self.assertEqual(result["level"], "YELLOW")

    def test_devanagari_digits(self):
        result = triage("३ दिन से खांसी")
        self.assertEqual(result["duration_days"], 3)
        self.assertEqual(result["level"], "YELLOW")

    # --- Age rules ---------------------------------------------------------

    def test_under_five_raises_green(self):
        result = triage("char saal ke bachhe ko khansi hai")
        self.assertEqual(result["age"], 4)
        self.assertEqual(result["level"], "YELLOW")
        self.assertIn("age rule", result["reason"])

    def test_age_five_stays_green(self):
        result = triage("paanch saal ke bachhe ko khansi hai")
        self.assertEqual(result["age"], 5)
        self.assertEqual(result["level"], "GREEN")

    def test_over_65_raises_green(self):
        result = triage("sattar saal ke buzurg ko khansi hai")
        self.assertEqual(result["age"], 70)
        self.assertEqual(result["level"], "YELLOW")

    def test_age_boundary_65_and_66(self):
        self.assertEqual(triage("khansi", age=65)["level"], "GREEN")
        self.assertEqual(triage("khansi", age=66)["level"], "YELLOW")

    def test_hindi_child_age(self):
        result = triage("चार साल के बच्चे को खांसी है")
        self.assertEqual(result["age"], 4)
        self.assertEqual(result["level"], "YELLOW")

    def test_age_months_for_infant(self):
        result = triage("chhe mahine ka baccha khansi")
        self.assertEqual(result["age"], 0.5)
        self.assertEqual(result["level"], "YELLOW")

    def test_english_age_and_duration_sentence(self):
        result = triage("my 4 year old child has cough for 3 days")
        self.assertEqual(result["age"], 4)
        self.assertEqual(result["duration_days"], 3)
        self.assertEqual(result["level"], "YELLOW")

    # --- Duration rules ----------------------------------------------------

    def test_three_days_raises_green(self):
        result = triage("teen din se khansi hai")
        self.assertEqual(result["duration_days"], 3)
        self.assertEqual(result["level"], "YELLOW")

    def test_two_days_stays_green(self):
        result = triage("do din se khansi hai")
        self.assertEqual(result["duration_days"], 2)
        self.assertEqual(result["level"], "GREEN")

    def test_weeks_and_months_duration(self):
        self.assertEqual(triage("do hafte se khansi")["duration_days"], 14)
        self.assertEqual(triage("ek mahine se khansi")["duration_days"], 30)
        self.assertEqual(triage("do hafte se khansi")["level"], "YELLOW")

    def test_explicit_duration_argument(self):
        self.assertEqual(triage("sir dard", duration_days=4)["level"], "YELLOW")

    def test_duration_word_today(self):
        result = triage("aaj khansi hai")
        self.assertEqual(result["duration_days"], 0)
        self.assertEqual(result["level"], "GREEN")

    # --- Metadata / read-back ---------------------------------------------

    def test_rules_are_marked_draft_not_doctor_validated(self):
        result = triage("khansi")
        self.assertEqual(result["rules_status"], "draft")
        self.assertFalse(result["doctor_validated"])
        self.assertIn("not doctor-validated", result["reason"])

    def test_read_back_includes_symptom_labels(self):
        result = triage("bukhar aur khansi")
        self.assertEqual(result["read_back"], "fever, cough")
        self.assertEqual(result["symptoms"], ["fever", "cough"])

    def test_multiple_symptoms_highest_level_wins(self):
        # cough is GREEN, stomach pain is YELLOW -> overall YELLOW.
        result = triage("khansi aur pet dard")
        self.assertEqual(result["level"], "YELLOW")
        self.assertEqual(result["symptoms"], ["cough", "stomach_pain"])


if __name__ == "__main__":
    unittest.main()
