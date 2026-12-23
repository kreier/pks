"""Hardware- and environment-agnostic configuration loader for PKS."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


def _load_yaml_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


@dataclass(frozen=True)
class StorageConfig:
    data_dir: Path = Path("./data")
    raw_vault: str = "raw_vault"
    curated_archive: str = "curated_archive"
    knowledge_base: str = "knowledge_base"
    archive_db: str = "archive.db"

    @property
    def raw_vault_dir(self) -> Path:
        return self.data_dir / self.raw_vault

    @property
    def raw_inbox_dir(self) -> Path:
        return self.raw_vault_dir / "inbox"

    @property
    def raw_archive_dir(self) -> Path:
        return self.raw_vault_dir / "archive"

    @property
    def curated_archive_dir(self) -> Path:
        return self.data_dir / self.curated_archive

    @property
    def archive_db_path(self) -> Path:
        return self.curated_archive_dir / self.archive_db

    @property
    def knowledge_base_dir(self) -> Path:
        return self.data_dir / self.knowledge_base


@dataclass(frozen=True)
class CuratorConfig:
    identities_file: Path = Path("config/identities.yml")
    filters_file: Path = Path("config/filters.yml")
    hash_algorithm: str = "sha256"
    preserve_source_copies: bool = True


@dataclass(frozen=True)
class SynthesizerConfig:
    provider: str = "mock"
    endpoint: str = "http://localhost:11434"
    model: str = "qwen2.5:14b"
    embedding_model: str = "nomic-embed-text"
    timeout_seconds: int = 180
    playbook_path: Path = Path("synthesis/playbook.md")
    workboard_path: Path = Path("synthesis/workboard.md")
    log_path: Path = Path("synthesis/log.md")
    templates_dir: Path = Path("templates")


@dataclass(frozen=True)
class CompanionConfig:
    default_search_limit: int = 5
    include_provenance: bool = True


@dataclass(frozen=True)
class PKSConfig:
    storage: StorageConfig = field(default_factory=StorageConfig)
    curator: CuratorConfig = field(default_factory=CuratorConfig)
    synthesizer: SynthesizerConfig = field(default_factory=SynthesizerConfig)
    companion: CompanionConfig = field(default_factory=CompanionConfig)

    @classmethod
    def load(
        cls,
        settings_path: Path | None = None,
        data_dir_override: Path | None = None,
    ) -> PKSConfig:
        """Load configuration from YAML with environment-variable overrides.

        Falls back to `config/settings.example.yml` when `config/settings.yml`
        does not exist yet so development and CI work out of the box.
        """
        if settings_path is None:
            candidate = Path("config/settings.yml")
            settings_path = candidate if candidate.exists() else Path("config/settings.example.yml")

        raw = _load_yaml_file(settings_path)
        s_raw = raw.get("storage", {}) or {}
        c_raw = raw.get("curator", {}) or {}
        y_raw = raw.get("synthesizer", {}) or {}
        m_raw = raw.get("companion", {}) or {}

        env_data_dir = os.environ.get("PKS_DATA_DIR")
        data_dir = (
            data_dir_override
            if data_dir_override is not None
            else Path(env_data_dir or s_raw.get("data_dir", "./data"))
        )

        storage = StorageConfig(
            data_dir=data_dir,
            raw_vault=str(s_raw.get("raw_vault", "raw_vault")),
            curated_archive=str(s_raw.get("curated_archive", "curated_archive")),
            knowledge_base=str(s_raw.get("knowledge_base", "knowledge_base")),
            archive_db=str(s_raw.get("archive_db", "archive.db")),
        )

        identities_file = Path(c_raw.get("identities_file", "config/identities.yml"))
        if not identities_file.exists():
            example = Path("config/identities.example.yml")
            if example.exists():
                identities_file = example

        filters_file = Path(c_raw.get("filters_file", "config/filters.yml"))
        if not filters_file.exists():
            example = Path("config/filters.example.yml")
            if example.exists():
                filters_file = example

        curator = CuratorConfig(
            identities_file=identities_file,
            filters_file=filters_file,
            hash_algorithm=str(c_raw.get("hash_algorithm", "sha256")),
            preserve_source_copies=bool(c_raw.get("preserve_source_copies", True)),
        )

        synthesizer = SynthesizerConfig(
            provider=str(os.environ.get("PKS_LLM_PROVIDER") or y_raw.get("provider", "mock")),
            endpoint=str(
                os.environ.get("PKS_LLM_ENDPOINT")
                or y_raw.get("endpoint", "http://localhost:11434")
            ),
            model=str(os.environ.get("PKS_LLM_MODEL") or y_raw.get("model", "qwen2.5:14b")),
            embedding_model=str(y_raw.get("embedding_model", "nomic-embed-text")),
            timeout_seconds=int(y_raw.get("timeout_seconds", 180)),
            playbook_path=Path(y_raw.get("playbook_path", "synthesis/playbook.md")),
            workboard_path=Path(y_raw.get("workboard_path", "synthesis/workboard.md")),
            log_path=Path(y_raw.get("log_path", "synthesis/log.md")),
            templates_dir=Path(y_raw.get("templates_dir", "templates")),
        )

        companion = CompanionConfig(
            default_search_limit=int(m_raw.get("default_search_limit", 5)),
            include_provenance=bool(m_raw.get("include_provenance", True)),
        )

        return cls(
            storage=storage,
            curator=curator,
            synthesizer=synthesizer,
            companion=companion,
        )
