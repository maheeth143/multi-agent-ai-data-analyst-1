
import unittest

from backend.app.upload_policy import (
    MAX_FILE_SIZE_BYTES,
    validate_upload_metadata,
)


class TestUploadPolicy(unittest.TestCase):

    def test_accepts_csv(self):
        validate_upload_metadata("sales.csv", 1024)

    def test_accepts_xlsx(self):
        validate_upload_metadata("sales.xlsx", 1024)

    def test_rejects_unsupported_extension(self):
        with self.assertRaises(ValueError):
            validate_upload_metadata("sales.pdf", 1024)

    def test_rejects_oversized_file(self):
        with self.assertRaises(ValueError):
            validate_upload_metadata(
                "large.csv",
                MAX_FILE_SIZE_BYTES + 1,
            )

    def test_rejects_negative_size(self):
        with self.assertRaises(ValueError):
            validate_upload_metadata("sales.csv", -1)

    def test_rejects_empty_filename(self):
        with self.assertRaises(ValueError):
            validate_upload_metadata("", 1024)


if __name__ == "__main__":
    unittest.main()
