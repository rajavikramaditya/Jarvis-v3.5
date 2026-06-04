import importlib
import sys
import unittest
from pathlib import Path

from core.contracts.config import (
    FeatureFlags,
    ModelSettings,
    PathSettings,
    Settings,
)


class ConfigContractsTests(unittest.TestCase):
    def test_settings_creation_works(self):
        settings = self._settings()

        self.assertEqual(settings.environment, "test")
        self.assertEqual(settings.paths.state_dir, "state")
        self.assertTrue(settings.models.local_model_enabled)
        self.assertFalse(settings.features.runtime_lifecycle_enabled)

    def test_invalid_environment_rejected(self):
        with self.assertRaises(ValueError):
            self._settings(environment="staging")

    def test_invalid_empty_path_rejected(self):
        with self.assertRaises(ValueError):
            PathSettings(
                state_dir="",
                cache_dir="state/cache",
                artifact_dir="state/artifacts",
                semantic_memory_db="data/semantic/semantic_memory.db",
                memory_db="data/memory/jarvis_memory.db",
            )

    def test_invalid_provider_rejected(self):
        with self.assertRaises(ValueError):
            ModelSettings(
                local_model_enabled=True,
                cloud_model_enabled=False,
                default_reasoning_provider="",
                default_embedding_provider="local",
            )

    def test_feature_flags_must_be_bool(self):
        with self.assertRaises(ValueError):
            FeatureFlags(
                semantic_memory_enabled=True,
                runtime_lifecycle_enabled=False,
                approvals_enabled=False,
                telemetry_enabled="yes",
                voice_enabled=False,
                code_agent_enabled=True,
            )

    def test_serialization_round_trip_works(self):
        settings = self._settings()
        restored = Settings.from_dict(settings.to_dict())

        self.assertEqual(restored.environment, "test")
        self.assertEqual(restored.paths.semantic_memory_db, settings.paths.semantic_memory_db)
        self.assertEqual(restored.models.default_reasoning_provider, "local")
        self.assertTrue(restored.features.semantic_memory_enabled)

    def test_importing_config_contracts_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        sys.modules.pop("core.contracts.config", None)
        importlib.import_module("core.contracts.config")

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def _settings(self, environment="test"):
        return Settings(
            environment=environment,
            paths=PathSettings(
                state_dir="state",
                cache_dir="state/cache",
                artifact_dir="state/artifacts",
                semantic_memory_db="data/semantic/semantic_memory.db",
                memory_db="data/memory/jarvis_memory.db",
            ),
            models=ModelSettings(
                local_model_enabled=True,
                cloud_model_enabled=False,
                default_reasoning_provider="local",
                default_embedding_provider="local",
            ),
            features=FeatureFlags(
                semantic_memory_enabled=True,
                runtime_lifecycle_enabled=False,
                approvals_enabled=False,
                telemetry_enabled=False,
                voice_enabled=False,
                code_agent_enabled=True,
            ),
        )

    def _runtime_state_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        patterns = [
            ".env",
            "ai/.env",
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
        ]
        found = set()

        for pattern in patterns:
            for path in root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(root).as_posix())

        return found


if __name__ == "__main__":
    unittest.main()
