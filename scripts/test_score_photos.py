"""The image model's scores: what still needs scoring, and the score itself (2026-12-16)."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from score_photos import plan, probability  # noqa: E402


class Plan(unittest.TestCase):

    def test_only_new_images_are_scored(self):
        kept, todo = plan(["a", "b"], {"filter": "f1", "scores": {"a": 0.9}}, "f1")
        self.assertEqual((kept, todo), ({"a": 0.9}, ["b"]))

    def test_a_retrained_filter_scores_everything_again(self):
        kept, todo = plan(["a", "b"], {"filter": "f1", "scores": {"a": 0.9}}, "f2")
        self.assertEqual((kept, todo), ({}, ["a", "b"]))

    def test_an_image_no_longer_a_candidate_is_dropped(self):
        kept, todo = plan(["b"], {"filter": "f1", "scores": {"a": 0.9, "b": 0.1}}, "f1")
        self.assertEqual((kept, todo), ({"b": 0.1}, []))


class Probability(unittest.TestCase):

    def test_logistic_of_weights_dot_embedding_plus_bias(self):
        self.assertAlmostEqual(probability([1.0, 2.0], 0.0, [0.0, 0.0]), 0.5)
        self.assertGreater(probability([1.0, 2.0], 0.0, [1.0, 1.0]), 0.95)
        self.assertLess(probability([1.0, 2.0], 0.0, [-1.0, -1.0]), 0.05)


if __name__ == "__main__":
    unittest.main()
