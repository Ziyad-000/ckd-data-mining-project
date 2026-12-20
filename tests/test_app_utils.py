import unittest
from pathlib import Path

import pandas as pd

from app_utils import (
    CKD_PROHIBITED,
    apply_cleaning,
    binary_target,
    iqr_outliers,
    missing_table,
)


class ApplicationUtilityTests(unittest.TestCase):
    def test_missing_table_and_cleaning_are_user_visible(self):
        frame = pd.DataFrame(
            {
                "number": [1.0, None, 3.0, 3.0],
                "category": ["A", None, "B", "B"],
            }
        )
        missing = missing_table(frame)
        cleaned, audit = apply_cleaning(
            frame,
            drop_duplicates=True,
            drop_high_missing_columns=None,
            numeric_method="median",
            categorical_method="unknown",
        )
        self.assertEqual(len(missing), 2)
        self.assertEqual(audit["before"]["rows"], 4)
        self.assertEqual(audit["after"]["rows"], 3)
        self.assertEqual(cleaned.isna().sum().sum(), 0)

    def test_iqr_is_reported_not_deleted(self):
        frame = pd.DataFrame({"value": [1, 2, 3, 4, 100]})
        count, lower, upper = iqr_outliers(frame, "value")
        self.assertGreater(count, 0)
        self.assertEqual(len(frame), 5)
        self.assertLess(lower, upper)

    def test_binary_target_mapping_and_invalid_target(self):
        frame = pd.DataFrame({"target": ["A", "B", "A"]})
        mapped, message = binary_target(frame, "target")
        self.assertEqual(sorted(mapped.unique().tolist()), [0, 1])
        self.assertIn("mapped", message)

        invalid = pd.DataFrame({"target": ["A", "A", "A"]})
        mapped, message = binary_target(invalid, "target")
        self.assertIsNone(mapped)
        self.assertIn("exactly 2", message)

    def test_ckd_prohibited_columns_are_explicit(self):
        required = {
            "participant_id",
            "ckd_stage",
            "ckd_present",
            "egfr",
            "serum_creatinine",
            "albumin_creatinine_ratio",
            "urine_albumin",
            "urine_creatinine",
            "blood_urea_nitrogen",
        }
        self.assertTrue(required.issubset(CKD_PROHIBITED))


if __name__ == "__main__":
    unittest.main()


class FixedApplicationLogicTests(unittest.TestCase):
    def test_ckd_config_is_fixed_and_generic_target_is_suggested(self):
        from app_utils import CKD_FEATURES, default_preprocessing_config

        ckd = pd.DataFrame({column: [1, 2] for column in CKD_FEATURES} | {"ckd_present": [0, 1]})
        config = default_preprocessing_config(ckd, "Prepared CKD example")
        self.assertEqual(config["target"], "ckd_present")
        self.assertEqual(config["features"], CKD_FEATURES)

        adult = pd.DataFrame({"age": [20, 30, 40], "income": ["<=50K", ">50K", "<=50K"]})
        config = default_preprocessing_config(adult, "adult.csv")
        self.assertEqual(config["target"], "income")
        self.assertEqual(config["features"], ["age"])

    def test_every_chart_type_builds_for_ckd_and_adult(self):
        from pathlib import Path
        from app_utils import build_chart

        root = Path(__file__).resolve().parents[1]
        datasets = [
            (pd.read_csv(root / "outputs/stage1_qa_followup/CKD_Cleaned_Stage1.csv"), "age", "bmi", "ethnicity"),
            (pd.read_csv(root / "test_datasets/adult.csv"), "age", "hours_per_week", "workclass"),
        ]
        for frame, x, y, category in datasets:
            for chart_type in ["Histogram", "Box"]:
                self.assertTrue(build_chart(frame, chart_type, x).data)
            for chart_type in ["Bar", "Count"]:
                self.assertTrue(build_chart(frame, chart_type, category).data)
            for chart_type in ["Scatter", "Line"]:
                self.assertTrue(build_chart(frame, chart_type, x, y).data)
                # Categorical X was a fragile/error-prone line-chart case.
                self.assertTrue(build_chart(frame, chart_type, category, y).data)
            self.assertTrue(build_chart(frame, "Correlation").data)

    def test_soft_voting_and_cv_selection(self):
        from app_utils import train_compare_models

        frame = pd.DataFrame({
            "x": list(range(60)),
            "group": ["A", "B"] * 30,
            "target": [0, 1] * 30,
        })
        result = train_compare_models(
            frame, "target", ["x", "group"], 0.2, 42,
            "median", "Unknown", "StandardScaler", "One-Hot",
        )
        self.assertIn("SoftVoting", result["metrics"]["model"].tolist())
        self.assertIn("cv_f1", result["metrics"].columns)
        self.assertIn("cross-validation", result["selection_rule"])
        self.assertIn("SoftVoting", result["roc_curves"])

    def test_duplicate_columns_and_export_helpers(self):
        import io
        from app_utils import analysis_summary_text, dataframe_csv_bytes, dataframe_excel_bytes, validate_frame

        frame = validate_frame(pd.DataFrame([[1, 2], [3, 4]], columns=["value", "value"]))
        self.assertEqual(frame.columns.tolist(), ["value", "value_2"])
        self.assertIn(b"value,value_2", dataframe_csv_bytes(frame))
        self.assertEqual(pd.read_excel(io.BytesIO(dataframe_excel_bytes(frame))).shape, (2, 2))
        self.assertIn("Rows: 2", analysis_summary_text(frame, "test.csv"))

    def test_log_scale_human_labels_and_coded_categories(self):
        from app_utils import (
            analysis_categorical_columns, analysis_numeric_columns, build_chart,
            display_value,
        )

        root = Path(__file__).resolve().parents[1]
        frame = pd.read_csv(root / "outputs/stage1_qa_followup/CKD_Cleaned_Stage1.csv")
        # Coded survey answers are categories, not measurements.
        self.assertNotIn("education_level", analysis_numeric_columns(frame, True))
        self.assertIn("education_level", analysis_categorical_columns(frame, True))
        self.assertNotIn("participant_id", analysis_numeric_columns(frame, True))
        self.assertEqual(display_value("education_level", 5.0, True), "College graduate or above")
        self.assertEqual(display_value("insulin_use", float("nan"), True), "Not applicable / missing")
        self.assertEqual(display_value("ckd_present", 1, True), "CKD label (1)")
        # Log display for the highly skewed urine albumin distribution.
        fig = build_chart(frame, "Histogram", "urine_albumin", log_scale=True, ckd_mode=True)
        self.assertIn("log scale", fig.layout.title.text)
        self.assertIn("log1p", fig.layout.xaxis.title.text)
        bar = build_chart(frame, "Bar", "education_level", ckd_mode=True)
        labels = list(bar.data[0].x)
        self.assertIn("College graduate or above", labels)
        self.assertNotIn("5.0", labels)
