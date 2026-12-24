import unittest
from release import release

candidate = "registry.example/quotes@sha256:" + "a" * 64


class Gates(unittest.TestCase):
    def setUp(self):
        self.writes = []
        self.quotes = iter(["INR 120"] * 3)

    def fake(self, *args):
        if args[0] == "set":
            self.writes.append(args[-1])
        if args[:2] == ("get", "--raw"):
            return next(self.quotes)
        return "quotes:v1"

    def test_block(self):
        for image, approval in [(candidate, False), ("quotes:latest", True)]:
            with self.assertRaises(ValueError):
                release(self.fake, image, approval)
        self.assertFalse(self.writes)

    def test_baseline(self):
        self.quotes = iter(["unhealthy"])
        with self.assertRaises(RuntimeError):
            release(self.fake, candidate, True)
        self.assertFalse(self.writes)

    def test_promote(self):
        release(self.fake, candidate, True)
        self.assertEqual(self.writes, ["api=" + candidate])

    def test_restore(self):
        self.quotes = iter(["INR 120", "bad", "INR 120"])
        with self.assertRaisesRegex(RuntimeError, "restored"):
            release(self.fake, candidate, True)
        self.assertEqual(self.writes, ["api=" + candidate, "api=quotes:v1"])

    def test_failed_restore(self):
        self.quotes = iter(["INR 120", "bad", "bad"])
        with self.assertRaisesRegex(RuntimeError, "Unexpected quote"):
            release(self.fake, candidate, True)
