import unittest

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from stage2_modeling import (
    BASE_FEATURES,
    CATEGORICAL_FEATURES,
    PROHIBITED_FEATURES,
    build_pipeline,
    map_stage_to_target,
    validate_features,
    validate_target,
)


class StageTwoValidationTests(unittest.TestCase):
    def test_stage_mapping_handles_stage_suffixes_and_unknown(self):
        self.assertEqual(map_stage_to_target("No CKD"), 0)
        self.assertEqual(map_stage_to_target("Stage 3a (Mild-Moderate)"), 1)
        self.assertEqual(map_stage_to_target("Stage 3b (Moderate-Severe)"), 1)
        self.assertEqual(map_stage_to_target("Stage 5"), 1)
        self.assertIsNone(map_stage_to_target("Unknown"))

    def test_target_check_rejects_mismatch_and_unmapped_rows(self):
        valid = pd.DataFrame(
            {
                "ckd_stage": ["No CKD", "Stage 1 (Kidney Damage)"],
                "ckd_present": [0, 1],
            }
        )
        audit = validate_target(valid)
        self.assertEqual(audit["mapping_mismatches"], 0)
        self.assertEqual(audit["unknown_or_unmapped_stages"], 0)

        mismatch = valid.copy()
        mismatch.loc[1, "ckd_present"] = 0
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_target(mismatch)

        unknown = valid.copy()
        unknown.loc[1, "ckd_stage"] = "Unknown"
        with self.assertRaisesRegex(ValueError, "Unmapped/Unknown"):
            validate_target(unknown)

    def test_prohibited_fields_are_enforced(self):
        for column in PROHIBITED_FEATURES:
            with self.subTest(column=column):
                with self.assertRaisesRegex(ValueError, "Prohibited"):
                    validate_features(BASE_FEATURES + [column])
        self.assertFalse(set(BASE_FEATURES).intersection(PROHIBITED_FEATURES))

    def test_pipeline_contains_training_time_imputation_and_unknown_safe_ohe(self):
        pipeline = build_pipeline("LogisticRegression")
        self.assertIsInstance(pipeline, Pipeline)
        transformer = pipeline.named_steps["preprocessor"]
        declared = {
            name: (transformer, columns)
            for name, transformer, columns in transformer.transformers
        }
        category_pipeline = declared["categorical"][0]
        self.assertEqual(
            dict(category_pipeline.named_steps["onehot"].get_params())["handle_unknown"],
            "ignore",
        )
        self.assertEqual(
            dict(category_pipeline.named_steps["imputer"].get_params())["fill_value"],
            "Unknown",
        )
        self.assertIn("education_level", CATEGORICAL_FEATURES)
        numeric_pipeline = declared["numeric"][0]
        self.assertIn("scaler", numeric_pipeline.named_steps)

    def test_tree_pipeline_does_not_scale_and_bun_is_only_explicit_ablation(self):
        tree = build_pipeline("RandomForest")
        declared = {
            name: (transformer, columns)
            for name, transformer, columns in tree.named_steps["preprocessor"].transformers
        }
        numeric_pipeline = declared["numeric"][0]
        self.assertNotIn("scaler", numeric_pipeline.named_steps)
        self.assertNotIn("blood_urea_nitrogen", BASE_FEATURES)
        bun_model = build_pipeline("RandomForest", include_bun=True)
        bun_declared = {
            name: (transformer, columns)
            for name, transformer, columns in bun_model.named_steps["preprocessor"].transformers
        }
        self.assertIn("blood_urea_nitrogen", bun_declared["numeric"][1])
        bun_numeric = bun_declared["numeric"][0]
        self.assertEqual(len(bun_numeric.steps), 1)


if __name__ == "__main__":
    unittest.main()
