"""Fixtures for the presentation-only interaction guard."""
import runpy
from pathlib import Path
import unittest


signature = runpy.run_path(str(Path(__file__).with_name("check-ui-layout-bindings.py")))["signature"]
BASE = """<layout xmlns:android="http://schemas.android.com/apk/res/android">
    <data><variable name="video" type="OldState" /></data>
    <LinearLayout>
      <Button android:id="@+id/play" android:background="@drawable/plain"
          android:nextFocusDown="@id/stop" android:enabled="@{video.ready}" />
      <Button android:id="@+id/stop" android:onClick="stop" />
    </LinearLayout>
</layout>"""


class LayoutBindings(unittest.TestCase):
    def test_graphite_background_and_accessibility_heading_are_allowed(self):
        self.assertEqual(signature(BASE),
                         signature(BASE.replace('android:background="@drawable/plain"',
                                                'android:background="@drawable/graphite" android:accessibilityHeading="true"')))

    def test_renaming_ids_or_action_or_focus_targets_changes_signature(self):
        for old, new in [("@+id/play", "@+id/replay"), ('onClick="stop"', 'onClick="play"'),
                         ('nextFocusDown="@id/stop"', 'nextFocusDown="@id/close"')]:
            with self.subTest(old=old):
                self.assertNotEqual(signature(BASE), signature(BASE.replace(old, new)))

    def test_changing_binding_expressions_or_layout_variables_changes_signature(self):
        for old, new in [("@{video.ready}", "@{video.loading}"), ("OldState", "NewState")]:
            with self.subTest(old=old):
                self.assertNotEqual(signature(BASE), signature(BASE.replace(old, new)))

    def test_dropping_a_bound_control_changes_signature(self):
        self.assertNotEqual(signature(BASE),
                            signature(BASE.replace('<Button android:id="@+id/stop" android:onClick="stop" />', "")))


if __name__ == "__main__":
    unittest.main()
