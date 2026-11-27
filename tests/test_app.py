import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def app(self):
        return AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20).run()

    def test_empty_dashboard_and_saving_progress(self):
        app = self.app()
        self.assertFalse(app.exception)
        app.selectbox[0].select("Science")
        app.number_input[0].set_value(45)
        next(button for button in app.button if "Save my progress" in button.label).click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state.logs), 1)
        self.assertEqual(app.session_state.logs[0]["Subject"], "Science")
        self.assertEqual(app.session_state.logs[0]["Hours"], 0.75)
        self.assertIn("Saved 45 minutes", app.success[0].value)

    def test_example_data_never_replaces_real_logs(self):
        app = self.app()
        next(button for button in app.button if "Save my progress" in button.label).click().run()
        saved = list(app.session_state.logs)
        app.button(key="demo-toggle").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state.demo_mode)
        self.assertEqual(app.session_state.logs, saved)
        self.assertTrue(next(button for button in app.button if "Save my progress" in button.label).disabled)
        app.button(key="demo-toggle").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.logs, saved)


if __name__ == "__main__":
    unittest.main()
