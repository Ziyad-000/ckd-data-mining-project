import unittest

import pandas as pd

from main import (
    CATEGORICAL_COLUMNS,
    CONTINUOUS_COLUMNS,
    _build_nhanes_crosswalk,
    _skip_pattern_audit,
    _skip_aware_category_rates,
    clean_dataset,
)


def make_row(participant_id, stage, target, **overrides):
    row = {column: 1.0 for column in CONTINUOUS_COLUMNS}
    row.update({column: 1.0 for column in CATEGORICAL_COLUMNS})
    row.update(
        {
            "participant_id": participant_id,
            "ckd_stage": stage,
            "ckd_present": target,
        }
    )
    row.update(overrides)
    return row


class CleanDatasetTests(unittest.TestCase):
    def test_excludes_unknown_rebuilds_target_and_converts_only_refused_codes(self):
        source = pd.DataFrame(
            [
                make_row(
                    101,
                    "Unknown",
                    1,
                    diabetes_diagnosed=9,
                    insulin_use=7,
                    diabetes_pills=9,
                    ever_smoked=7,
                    current_smoker=9,
                    education_level=9,
                ),
                make_row(
                    102,
                    "No CKD",
                    0,
                    diabetes_diagnosed=3,
                    insulin_use=2,
                    diabetes_pills=1,
                    ever_smoked=1,
                    current_smoker=2,
                    education_level=5,
                ),
                make_row(
                    103,
                    "Stage 1 (Kidney Damage)",
                    1,
                    diabetes_diagnosed=1,
                    insulin_use=1,
                    diabetes_pills=2,
                    ever_smoked=2,
                    current_smoker=None,
                    education_level=4,
                ),
            ]
        )
        original = source.copy(deep=True)

        cleaned, audit = clean_dataset(source)

        self.assertEqual(len(cleaned), 2)
        self.assertEqual(set(cleaned["participant_id"]), {102, 103})
        self.assertEqual(cleaned["ckd_present"].tolist(), [0, 1])
        borderline = cleaned.loc[cleaned["participant_id"].eq(102), "diabetes_diagnosed"].iloc[0]
        self.assertEqual(borderline, 3)
        self.assertEqual(audit["unknown_stage_rows_excluded"], 1)
        self.assertEqual(audit["unknown_rows_with_source_target_1"], 1)
        self.assertEqual(audit["known_stage_target_mismatches"], 0)
        self.assertTrue(source.equals(original), "The source dataframe must not be mutated.")

    def test_removes_only_complete_duplicate_rows(self):
        row = make_row(150, "No CKD", 0)
        cleaned, audit = clean_dataset(pd.DataFrame([row, row.copy()]))
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(audit["exact_duplicates_removed"], 1)
        self.assertEqual(audit["duplicate_participant_ids"], 0)

    def test_fails_when_known_stage_and_supplied_target_disagree(self):
        source = pd.DataFrame(
            [
                make_row(201, "No CKD", 1),
                make_row(202, "Unknown", 1),
            ]
        )
        with self.assertRaisesRegex(ValueError, "conflicts with ckd_stage"):
            clean_dataset(source)

    def test_fails_on_duplicate_participant_ids_not_exact_duplicates(self):
        first = make_row(301, "No CKD", 0)
        second = make_row(301, "Stage 1 (Kidney Damage)", 1)
        with self.assertRaisesRegex(ValueError, "Repeated participant_id"):
            clean_dataset(pd.DataFrame([first, second]))

    def test_skip_aware_rates_separate_not_asked_from_missing_response(self):
        frame = pd.DataFrame(
            [
                make_row(
                    401,
                    "No CKD",
                    0,
                    age=17,
                    education_level=None,
                    diabetes_diagnosed=2,
                    insulin_use=None,
                    diabetes_pills=None,
                    ever_smoked=None,
                    current_smoker=None,
                ),
                make_row(
                    402,
                    "No CKD",
                    0,
                    age=20,
                    education_level=None,
                    diabetes_diagnosed=1,
                    insulin_use=None,
                    diabetes_pills=None,
                    ever_smoked=1,
                    current_smoker=None,
                ),
                make_row(
                    403,
                    "No CKD",
                    0,
                    age=25,
                    diabetes_diagnosed=None,
                    insulin_use=None,
                    diabetes_pills=None,
                    ever_smoked=None,
                    current_smoker=None,
                ),
            ]
        )
        rates = _skip_aware_category_rates(frame)
        education = rates.loc[rates["column"].eq("education_level"), "category"]
        insulin = rates.loc[rates["column"].eq("insulin_use"), "category"]
        smoker = rates.loc[rates["column"].eq("current_smoker"), "category"]
        diagnosis = rates.loc[rates["column"].eq("diabetes_diagnosed"), "category"]
        self.assertIn("Not applicable (under age 20)", set(education))
        self.assertIn("Missing response among eligible adults", set(education))
        self.assertIn("Not asked (diagnosis was not Yes)", set(insulin))
        self.assertIn("Missing response among eligible", set(insulin))
        self.assertIn("Not applicable (under age 18)", set(smoker))
        self.assertIn("Missing response among eligible", set(smoker))
        self.assertIn("Eligibility unclear (ever_smoked missing)", set(smoker))
        self.assertIn("Missing response among age-eligible", set(diagnosis))

    def test_skip_audit_partitions_rows_and_preserves_unknown_branch_eligibility(self):
        frame = pd.DataFrame(
            [
                make_row(
                    501, "No CKD", 0, age=17, diabetes_diagnosed=2,
                    insulin_use=None, diabetes_pills=None, ever_smoked=None,
                    current_smoker=None, education_level=None,
                ),
                make_row(
                    502, "No CKD", 0, age=20, diabetes_diagnosed=1,
                    insulin_use=None, diabetes_pills=None, ever_smoked=None,
                    current_smoker=None, education_level=None,
                ),
                make_row(
                    503, "No CKD", 0, age=30, diabetes_diagnosed=None,
                    insulin_use=None, diabetes_pills=None, ever_smoked=2,
                    current_smoker=None, education_level=4,
                ),
                make_row(
                    504, "No CKD", 0, age=None, diabetes_diagnosed=None,
                    insulin_use=None, diabetes_pills=None, ever_smoked=None,
                    current_smoker=None, education_level=None,
                ),
            ]
        )

        audit, _ = _skip_pattern_audit(frame)
        totals = audit.groupby("variable")["count"].sum()
        self.assertEqual(set(totals.index), {
            "diabetes_diagnosed", "ever_smoked", "insulin_use",
            "current_smoker", "education_level", "diabetes_pills",
        })
        self.assertTrue(totals.eq(len(frame)).all())

        current = audit.loc[audit["variable"].eq("current_smoker")].set_index("status")["count"]
        self.assertEqual(current["Eligibility unknown (ever_smoked missing)"], 1)
        self.assertEqual(current["Eligibility unknown (age missing)"], 1)
        self.assertEqual(current["Not asked by documented skip pattern (ever_smoked = No)"], 1)
        self.assertEqual(current["Not applicable by documented age rule (<18)"], 1)

        diagnosis = audit.loc[audit["variable"].eq("diabetes_diagnosed")].set_index("status")["count"]
        self.assertEqual(diagnosis["Missing response among age-eligible (>=1)"], 1)
        self.assertEqual(diagnosis["Eligibility unknown (age missing)"], 1)

        pills = audit.loc[audit["variable"].eq("diabetes_pills")].set_index("status")["count"]
        self.assertEqual(
            pills["Eligibility unknown (prediabetes/diagnosis condition not established)"], 2
        )

    def test_crosswalk_marks_unverifiable_mappings_explicitly(self):
        crosswalk = _build_nhanes_crosswalk(["age", "bp_systolic", "ckd_stage"])
        self.assertEqual(len(crosswalk), 3)
        blood_pressure = crosswalk.loc[crosswalk["readable_column"].eq("bp_systolic")].iloc[0]
        stage = crosswalk.loc[crosswalk["readable_column"].eq("ckd_stage")].iloc[0]
        self.assertEqual(blood_pressure["mapping_status"], "unconfirmed_aggregate")
        self.assertEqual(stage["mapping_status"], "unconfirmed_derived")
        self.assertTrue(crosswalk["evidence_and_limit"].str.len().gt(0).all())


if __name__ == "__main__":
    unittest.main()
