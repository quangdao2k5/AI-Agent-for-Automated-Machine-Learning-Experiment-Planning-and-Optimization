import io
import unittest
import zipfile

import numpy as np
import pandas as pd

from scripts.prepare_data import audit_frame, load_frame


class DataPreparationTests(unittest.TestCase):
    def test_identical_features_share_group_even_with_conflicting_labels(self):
        frame = pd.DataFrame({"value": [1.0, 1.0, 1.0, 2.0],
                              "category": [np.nan, np.nan, np.nan, "a"],
                              "target": [0, 0, 1, 1]})
        profile, groups = audit_frame(frame, ["category"], None)
        self.assertEqual(groups.iloc[0], groups.iloc[2])
        self.assertNotEqual(groups.iloc[0], groups.iloc[3])
        self.assertEqual(profile["duplicate_xy_rows_beyond_first"], 1)
        self.assertEqual(profile["duplicate_x_rows_beyond_first"], 2)
        self.assertEqual(profile["conflicting_label_feature_groups"], 1)
        self.assertEqual(len(frame), 4)  # no label-based removal

    def adult_archive(self, test_target=">50K."):
        data = io.BytesIO()
        base = "39, ?, 77516, Bachelors, 13, Never-married, ?, Not-in-family, White, Male, 2174, 0, 40, United-States, "
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("adult.data", base + "<=50K\n")
            archive.writestr("adult.test", "|1x3 Cross validator\n" + base + test_target + "\n")
        data.seek(0)
        return zipfile.ZipFile(data)

    def test_adult_two_files_normalize_labels_and_missing_tokens(self):
        with self.adult_archive() as archive:
            frame, categorical, mapping, ids = load_frame("adult", archive)
        self.assertEqual(frame["target"].tolist(), [0, 1])
        self.assertEqual(frame["workclass"].isna().sum(), 2)
        self.assertEqual(frame["occupation"].isna().sum(), 2)
        self.assertEqual(len(categorical), 8)
        self.assertIsNone(ids)

    def test_unknown_target_is_rejected_instead_of_silently_dropped(self):
        with self.adult_archive("UNKNOWN.") as archive:
            with self.assertRaisesRegex(ValueError, "Invalid or missing target"):
                load_frame("adult", archive)


if __name__ == "__main__":
    unittest.main()
