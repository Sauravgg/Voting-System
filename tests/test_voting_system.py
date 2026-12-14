import tempfile
import unittest
from pathlib import Path

from voting_store import AlreadyVotedError, VotingStore


class VotingStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = VotingStore(Path(self.temp_dir.name) / "test.db")
        self.voter_id = self.store.register("saurav", "correct-horse-battery")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_is_not_stored_as_plain_text(self):
        import sqlite3
        with sqlite3.connect(self.store.database_path) as db:
            stored = db.execute("SELECT salt, password_hash FROM voters").fetchone()
        self.assertNotEqual(stored[1], b"correct-horse-battery")
        self.assertNotEqual(stored[0], b"")

    def test_authentication(self):
        self.assertEqual(self.store.authenticate("SAURAV", "correct-horse-battery"), self.voter_id)
        self.assertIsNone(self.store.authenticate("saurav", "wrong-password"))

    def test_duplicate_username_is_rejected_case_insensitively(self):
        with self.assertRaises(ValueError):
            self.store.register("SAURAV", "another-password")

    def test_vote_is_persisted_and_only_one_per_voter(self):
        self.store.cast_vote(self.voter_id, "1")
        self.assertTrue(self.store.has_voted(self.voter_id))
        with self.assertRaises(AlreadyVotedError):
            self.store.cast_vote(self.voter_id, "2")
        self.assertEqual(dict(self.store.results())["Candidate One"], 1)
        self.assertEqual(dict(self.store.results())["Candidate Two"], 0)

    def test_invalid_candidate_is_rejected(self):
        with self.assertRaises(AlreadyVotedError):
            self.store.cast_vote(self.voter_id, "missing")


if __name__ == "__main__":
    unittest.main()
