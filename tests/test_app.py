import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "streamlit_app.py")


class StreamlitApplicationTests(unittest.TestCase):
    def test_app_starts_without_exception(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        self.assertFalse(app.exception)

    def test_data_explorer_page_is_registered(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.switch_page(str(ROOT / "app_pages" / "data_explorer.py")).run()
        self.assertFalse(app.exception)

    def test_dashboard_handles_empty_state(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.switch_page(str(ROOT / "app_pages" / "dashboard.py")).run()
        self.assertFalse(app.exception)

    def test_prediction_page_handles_missing_pipeline_safely(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.switch_page(str(ROOT / "app_pages" / "prediction.py")).run()
        self.assertFalse(app.exception)

    def test_adult_csv_upload_loads_in_data_explorer(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.switch_page(str(ROOT / "app_pages" / "data_explorer.py")).run()
        adult_path = ROOT / "test_datasets" / "adult.csv"
        app.file_uploader(key="data_upload").upload(
            "adult.csv",
            adult_path.read_bytes(),
        ).run()
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()


class FixedPageTests(unittest.TestCase):
    def _app_with_ckd(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.switch_page(str(ROOT / "app_pages" / "data_explorer.py")).run()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        return app

    def test_ckd_load_sets_fixed_preprocessing(self):
        app = self._app_with_ckd()
        self.assertEqual(app.session_state["data_source_name"], "Prepared CKD example")
        self.assertEqual(app.session_state["preprocessing_config"]["target"], "ckd_present")
        self.assertEqual(len(app.session_state["preprocessing_config"]["features"]), 13)
        app.switch_page(str(ROOT / "app_pages" / "preprocessing.py")).run()
        self.assertFalse(app.exception)

    def test_every_page_opens_with_ckd_loaded(self):
        app = self._app_with_ckd()
        for page in [
            "dashboard.py", "cleaning.py", "eda.py", "visualization.py",
            "preprocessing.py", "machine_learning.py", "prediction.py", "export.py",
        ]:
            app.switch_page(str(ROOT / "app_pages" / page)).run()
            self.assertFalse(app.exception, page)

    def test_every_visualization_type_opens(self):
        app = self._app_with_ckd()
        app.switch_page(str(ROOT / "app_pages" / "visualization.py")).run()
        for chart_type in ["Histogram", "Bar", "Box", "Scatter", "Line", "Count", "Correlation"]:
            app.segmented_control(key="viz_chart_type").set_value(chart_type).run()
            self.assertFalse(app.exception, chart_type)
            self.assertFalse(app.error, chart_type)

    def test_excel_upload_and_stale_state_clearing(self):
        app = self._app_with_ckd()
        app.session_state["training_metrics"] = {"old": True}
        app.switch_page(str(ROOT / "app_pages" / "data_explorer.py")).run()
        sample = ROOT / "test_datasets" / "adult_sample.xlsx"
        app.file_uploader(key="data_upload").upload("adult_sample.xlsx", sample.read_bytes()).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["data_source_name"], "adult_sample.xlsx")
        self.assertIsNone(app.session_state["training_metrics"])
        self.assertEqual(app.session_state["preprocessing_config"]["target"], "income")
