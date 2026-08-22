from __future__ import annotations

import unittest

from scripts import check_environment as env


class VersionParsingTests(unittest.TestCase):
    def test_parse_python_version(self) -> None:
        version = env.parse_python_version("Python 3.12.10")

        self.assertIsNotNone(version)
        assert version is not None
        self.assertEqual((version.major, version.minor, version.patch), (3, 12, 10))

    def test_parse_git_version(self) -> None:
        version = env.parse_git_version("git version 2.51.2.windows.1")

        self.assertIsNotNone(version)
        assert version is not None
        self.assertEqual((version.major, version.minor, version.patch), (2, 51, 2))

    def test_parse_compose_version(self) -> None:
        version = env.parse_compose_version("Docker Compose version v2.35.1-desktop.1")

        self.assertIsNotNone(version)
        assert version is not None
        self.assertEqual((version.major, version.minor, version.patch), (2, 35, 1))

    def test_parse_docker_ostype(self) -> None:
        self.assertEqual(env.parse_docker_ostype("linux"), "linux")
        self.assertEqual(env.parse_docker_ostype("Server:\n OSType: windows"), "windows")
        self.assertIsNone(env.parse_docker_ostype("unknown"))


class RequirementEvaluationTests(unittest.TestCase):
    def test_python_requires_312(self) -> None:
        passing = env.evaluate_python_312(env.ParsedVersion(3, 12, 10, "3.12.10"))
        failing = env.evaluate_python_312(env.ParsedVersion(3, 11, 9, "3.11.9"))

        self.assertEqual(passing.status, env.Status.PASS)
        self.assertEqual(failing.status, env.Status.FAIL)

    def test_git_requires_reasonably_modern_major(self) -> None:
        passing = env.evaluate_git_version(env.ParsedVersion(2, 51, 2, "2.51.2"))
        failing = env.evaluate_git_version(env.ParsedVersion(1, 9, 5, "1.9.5"))

        self.assertEqual(passing.status, env.Status.PASS)
        self.assertEqual(failing.status, env.Status.FAIL)

    def test_compose_requires_v2(self) -> None:
        passing = env.require_compose_v2(env.ParsedVersion(2, 35, 1, "2.35.1"))
        failing = env.require_compose_v2(env.ParsedVersion(1, 29, 2, "1.29.2"))

        self.assertEqual(passing.status, env.Status.PASS)
        self.assertEqual(failing.status, env.Status.FAIL)

    def test_docker_container_mode_evaluation(self) -> None:
        self.assertEqual(env.evaluate_docker_ostype("linux").status, env.Status.PASS)
        self.assertEqual(env.evaluate_docker_ostype("windows").status, env.Status.FAIL)
        self.assertEqual(env.evaluate_docker_ostype(None).status, env.Status.WARN)
        self.assertFalse(env.evaluate_docker_ostype(None).mandatory)

    def test_exit_code_uses_mandatory_failures(self) -> None:
        passing_results = [env.CheckResult("A", env.Status.PASS, "ok")]
        failing_results = [env.CheckResult("A", env.Status.FAIL, "bad")]
        warning_results = [env.CheckResult("A", env.Status.WARN, "check", mandatory=False)]

        self.assertEqual(env.exit_code_for(passing_results), 0)
        self.assertEqual(env.exit_code_for(warning_results), 0)
        self.assertEqual(env.exit_code_for(failing_results), 1)


if __name__ == "__main__":
    unittest.main()
