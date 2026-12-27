#!/usr/bin/env python3
"""Field AI Deploy CLI — manage customer deployments from the terminal."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def cmd_validate(args):
    """Validate a customer configuration file."""
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: config file not found: {config_path}")
        sys.exit(1)

    try:
        import yaml
        with open(config_path) as f:
            config = yaml.safe_load(f)
    except Exception as e:
        print(f"Error: invalid YAML: {e}")
        sys.exit(1)

    errors = []
    required_sections = ["llm", "vector_store", "guardrails"]
    for section in required_sections:
        if section not in config:
            errors.append(f"Missing required section: {section}")

    if "llm" in config:
        if "provider" not in config["llm"]:
            errors.append("llm.provider is required")
        if "model" not in config["llm"]:
            errors.append("llm.model is required")

    if "guardrails" in config and "pii" in config["guardrails"]:
        if not config["guardrails"]["pii"].get("enabled"):
            errors.append("Warning: PII redaction is disabled")

    if errors:
        print(f"Validation failed for {config_path}:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)
    else:
        print(f"Config valid: {config_path}")


def cmd_status(args):
    """Check the status of all deployment services."""
    subprocess.run(["bash", "scripts/health_check.sh"], check=False)


def cmd_ingest(args):
    """Run data ingestion for a customer configuration."""
    print(f"Ingesting data from config: {args.config}")
    print(f"  Dry run: {args.dry_run}")
    if args.dry_run:
        print("  Would ingest the following sources:")
        try:
            import yaml
            with open(args.config) as f:
                config = yaml.safe_load(f)
            for source in config.get("sources", []):
                print(f"    - {source['type']}: {source.get('path', source.get('endpoint', 'N/A'))}")
        except Exception as e:
            print(f"  Error reading config: {e}")
    else:
        from field_deploy.ingest.pipeline import IngestPipeline
        pipeline = IngestPipeline(args.config)
        pipeline.run()


def cmd_logs(args):
    """Tail deployment logs."""
    log_path = args.path or "/var/log/field-deploy/audit.jsonl"
    n = args.lines
    try:
        subprocess.run(["tail", f"-n{n}", "-f" if args.follow else "", log_path], check=True)
    except FileNotFoundError:
        print(f"Log file not found: {log_path}")
    except KeyboardInterrupt:
        pass


def main():
    parser = argparse.ArgumentParser(
        prog="field-ai",
        description="Field AI Deploy — manage customer AI deployments",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # validate
    p_validate = subparsers.add_parser("validate", help="Validate a customer config")
    p_validate.add_argument("config", help="Path to the YAML config file")
    p_validate.set_defaults(func=cmd_validate)

    # status
    p_status = subparsers.add_parser("status", help="Check deployment health")
    p_status.set_defaults(func=cmd_status)

    # ingest
    p_ingest = subparsers.add_parser("ingest", help="Run data ingestion")
    p_ingest.add_argument("config", help="Path to the YAML config file")
    p_ingest.add_argument("--dry-run", action="store_true", help="Show what would be ingested")
    p_ingest.set_defaults(func=cmd_ingest)

    # logs
    p_logs = subparsers.add_parser("logs", help="Tail deployment logs")
    p_logs.add_argument("--path", help="Log file path")
    p_logs.add_argument("-n", "--lines", type=int, default=50, help="Number of lines")
    p_logs.add_argument("-f", "--follow", action="store_true", help="Follow log output")
    p_logs.set_defaults(func=cmd_logs)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
