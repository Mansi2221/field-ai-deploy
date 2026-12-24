import os
import tempfile

import pytest
import yaml

from field_deploy.config import FieldDeployConfig, load_config


MINIMAL_CONFIG = {
    "customer": {"name": "Test Corp"},
    "data_sources": [{"type": "pdf_directory", "path": "/data/docs"}],
    "ai": {
        "llm": {"provider": "anthropic", "model": "claude-sonnet-4-20250514"},
        "embedding": {"provider": "openai", "model": "text-embedding-3-small"},
    },
}


def write_config(data: dict) -> str:
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False)
    yaml.dump(data, f)
    f.close()
    return f.name


def test_load_minimal_config():
    path = write_config(MINIMAL_CONFIG)
    config = load_config(path)
    assert config.customer.name == "Test Corp"
    assert config.ai.llm.provider == "anthropic"
    assert len(config.data_sources) == 1
    os.unlink(path)


def test_defaults_applied():
    path = write_config(MINIMAL_CONFIG)
    config = load_config(path)
    assert config.guardrails.pii_redaction is True
    assert config.retrieval.top_k == 5
    assert config.server.port == 8000
    os.unlink(path)


def test_env_var_resolution():
    os.environ["TEST_DB_URL"] = "postgresql://localhost/test"
    config_data = {
        **MINIMAL_CONFIG,
        "data_sources": [
            {"type": "postgres", "connection": "${TEST_DB_URL}", "query": "SELECT 1"},
        ],
    }
    path = write_config(config_data)
    config = load_config(path)
    assert config.data_sources[0].connection == "postgresql://localhost/test"
    os.unlink(path)
    del os.environ["TEST_DB_URL"]


def test_missing_env_var_raises():
    config_data = {
        **MINIMAL_CONFIG,
        "data_sources": [
            {"type": "api", "url": "${NONEXISTENT_VAR}"},
        ],
    }
    path = write_config(config_data)
    with pytest.raises(ValueError, match="NONEXISTENT_VAR"):
        load_config(path)
    os.unlink(path)
