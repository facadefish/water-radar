#!/usr/bin/env python3
"""
Water Radar — Search Orchestrator

Reads search queries from profile.yaml and generates structured search tasks.
Can operate in two modes:
  1. Agent mode (default): Outputs JSON task list for AI agent to execute web searches.
  2. Direct mode: Attempts to use firecrawl-search if available.

Usage:
  python3 scripts/search.py                    # Agent mode → JSON task list
  python3 scripts/search.py --direct           # Direct mode (requires firecrawl)
  python3 scripts/search.py --direct 2>/dev/null | python3 scripts/score.py
"""

import json
import sys
import os
import yaml


def find_project_root():
    """Walk up from script location to find profile.yaml."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.exists(os.path.join(base, "profile.yaml")):
        return base
    # Fallback: current working directory
    if os.path.exists("profile.yaml"):
        return os.getcwd()
    return base


def load_config(root=None):
    if root is None:
        root = find_project_root()
    config_path = os.path.join(root, "profile.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def generate_search_tasks(config):
    """Generate structured search tasks from config, grouped by source layer."""
    sources = config.get("sources", {})
    tasks = []

    for layer_name, layer_cfg in sources.items():
        queries = layer_cfg.get("queries", [])
        time_range = layer_cfg.get("time_range", "week")
        limit = layer_cfg.get("limit_per_query", 5)

        for query in queries:
            tasks.append({
                "layer": layer_name,
                "query": query,
                "time_range": time_range,
                "max_results": limit,
                "lang": "zh" if any("\u4e00" <= c <= "\u9fff" for c in query) else "en",
            })

    return tasks


def search_direct(tasks):
    """Try firecrawl-search for each task. Returns results list."""
    try:
        from firecrawl import FirecrawlApp
    except ImportError:
        print("firecrawl not installed. Use agent mode (default).", file=sys.stderr)
        sys.exit(1)

    api_key = os.environ.get("FIRECRAWL_API_KEY")
    if not api_key:
        print("FIRECRAWL_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    app = FirecrawlApp(api_key=api_key)
    all_results = []

    for task in tasks:
        try:
            results = app.search(task["query"], limit=task["max_results"])
            for r in results.get("data", results if isinstance(results, list) else []):
                all_results.append({
                    "title": r.get("title", ""),
                    "summary": r.get("description", r.get("snippet", "")),
                    "url": r.get("url", r.get("link", "")),
                    "source": task["layer"],
                    "date": r.get("publishedDate", r.get("date", "")),
                })
        except Exception as e:
            print(f"Search error for '{task['query']}': {e}", file=sys.stderr)

    return all_results


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    config = load_config()
    tasks = generate_search_tasks(config)

    mode = "--direct" in sys.argv

    if mode:
        results = search_direct(tasks)
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        # Agent mode: output task list for AI agent to execute
        output = {
            "mode": "agent",
            "description": "Execute these web searches, collect results, and pipe into score.py",
            "total_tasks": len(tasks),
            "tasks": tasks,
            "pipeline": "python3 scripts/search.py | <agent_search> | python3 scripts/score.py",
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
