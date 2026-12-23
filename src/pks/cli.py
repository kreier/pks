"""Command-line interface for the Personal Knowledge System (PKS)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pks import __version__
from pks.companion import Companion
from pks.config import PKSConfig
from pks.curator import CuratorPipeline
from pks.storage import ensure_buckets
from pks.synthesizer import Synthesizer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pks",
        description="Personal Knowledge System — Raw Vault, Curated Archive, Knowledge Base.",
    )
    parser.add_argument("--version", action="version", version=f"pks {__version__}")
    parser.add_argument("--config", type=Path, default=None, help="Path to settings.yml")
    parser.add_argument("--data-dir", type=Path, default=None, help="Override PKS data directory")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize the three-bucket directory layout")

    curate_p = sub.add_parser("curate", help="Run the deterministic Curator pipeline")
    curate_p.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional directory to scan instead of raw_vault/inbox/",
    )

    stats_p = sub.add_parser("stats", help="Show exact statistics from the Curated Archive")
    stats_p.add_argument("--person", type=str, default=None, help="Filter counts by person_id")
    stats_p.add_argument("--type", dest="source_type", type=str, default=None, help="Source type")

    synth_p = sub.add_parser("synthesize", help="Run the Synthesizer over Curated Archive records")
    synth_p.add_argument("--limit", type=int, default=50, help="Max records to include")
    synth_p.add_argument("--no-log", action="store_true", help="Do not append to synthesis/log.md")

    ask_p = sub.add_parser("ask", help="Query the Companion interface")
    ask_p.add_argument("question", type=str, help="Natural-language question")

    sub.add_parser("status", help="Display configured paths and bucket status")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = PKSConfig.load(settings_path=args.config, data_dir_override=args.data_dir)

    if args.command == "init":
        ensure_buckets(config.storage)
        print(f"Initialized PKS buckets at: {config.storage.data_dir}")
        return 0

    if args.command == "curate":
        pipeline = CuratorPipeline(config)
        stats = pipeline.run(source_dir=args.source)
        print(json.dumps(stats.__dict__, indent=2))
        return 1 if stats.errors else 0

    if args.command == "stats":
        companion = Companion(config)
        if args.person:
            data = companion.count_person_messages(args.person, args.source_type)
        else:
            data = companion.exact_stats()
        print(json.dumps(data, indent=2))
        return 0

    if args.command == "synthesize":
        synth = Synthesizer(config)
        written = synth.run(limit=args.limit, append_log=not args.no_log)
        print(json.dumps([str(p) for p in written], indent=2))
        return 0

    if args.command == "ask":
        companion = Companion(config)
        print(companion.answer(args.question))
        return 0

    if args.command == "status":
        companion = Companion(config)
        info = {
            "version": __version__,
            "data_dir": str(config.storage.data_dir),
            "raw_vault": str(config.storage.raw_vault_dir),
            "curated_archive_db": str(config.storage.archive_db_path),
            "knowledge_base": str(config.storage.knowledge_base_dir),
            "synthesizer_provider": config.synthesizer.provider,
            "stats": companion.exact_stats(),
        }
        print(json.dumps(info, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
