"""Offline test launcher. Run from the isolated directory of fixed Blob inputs."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
suite = unittest.defaultTestLoader.loadTestsFromName("test_hosted_specialty_bootstrap")
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
