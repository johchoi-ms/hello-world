"""Analyze a local HTML file, extract structured data, and optionally generate insights using OpenAI.

Usage (basic):
    python analyze_html.py index.html --no-openai

With OpenAI insight (requires OPENAI_API_KEY env var):
    python analyze_html.py index.html

Outputs:
 - Prints JSON summary to stdout
 - If OpenAI enabled, prints an additional "insights" section

Dependencies: beautifulsoup4, openai
"""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    from bs4 import BeautifulSoup  # type: ignore
except ImportError as e:  # pragma: no cover
    print("Missing dependency: beautifulsoup4. Install with: pip install beautifulsoup4", file=sys.stderr)
    raise

# OpenAI is optional; we lazily import and handle absence when needed.
OpenAIClient = None  # type: ignore

@dataclass
class HTMLSummary:
    file: str
    title: Optional[str]
    meta: List[Dict[str, str]]
    headings: Dict[str, List[str]]
    links: List[Dict[str, str]]
    text_stats: Dict[str, Any]


def extract_text_tokens(text: str) -> List[str]:
    # Lowercase and split on non-word characters; filter short tokens.
    tokens = re.split(r"\W+", text.lower())
    return [t for t in tokens if t and len(t) > 2]


def summarize_html(path: Path) -> HTMLSummary:
    html = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.string.strip() if soup.title and soup.title.string else None

    meta_tags: List[Dict[str, str]] = []
    for m in soup.find_all("meta"):
        d: Dict[str, str] = {}
        for attr in ("name", "property", "content", "charset"):
            if m.has_attr(attr):
                d[attr] = m.get(attr)  # type: ignore
        if d:
            meta_tags.append(d)

    headings: Dict[str, List[str]] = {f"h{i}": [] for i in range(1, 7)}
    for level in range(1, 7):
        for h in soup.find_all(f"h{level}"):
            txt = h.get_text(strip=True)
            if txt:
                headings[f"h{level}"].append(txt)

    links: List[Dict[str, str]] = []
    for a in soup.find_all("a"):
        href = a.get("href") or ""
        text = a.get_text(strip=True)
        if href or text:
            links.append({"href": href, "text": text})

    # Visible text for basic stats (exclude script/style)
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    visible_text = soup.get_text(separator=" ")
    tokens = extract_text_tokens(visible_text)
    counter = Counter(tokens)
    most_common = counter.most_common(10)

    text_stats = {
        "char_count": len(visible_text),
        "word_count": len(tokens),
        "unique_words": len(counter),
        "top_terms": most_common,
    }

    return HTMLSummary(
        file=str(path),
        title=title,
        meta=meta_tags,
        headings=headings,
        links=links,
        text_stats=text_stats,
    )


def ensure_openai_client(model: str):
    global OpenAIClient
    if OpenAIClient is None:
        try:
            from openai import OpenAI  # type: ignore
        except ImportError:
            raise RuntimeError("openai package not installed. Install with: pip install openai")
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable not set.")
        OpenAIClient = OpenAI(api_key=api_key)
    return OpenAIClient


def generate_insights(summary: HTMLSummary, model: str = "gpt-4o-mini") -> str:
    client = ensure_openai_client(model)
    summary_json = json.dumps(asdict(summary), indent=2)

    prompt = (
        "You are an assistant analyzing a single small static web page. "
        "Given the structured JSON summary below, provide concise insights: "
        "1) Purpose of the page 2) Notable content gaps or SEO improvements 3) Suggestions for accessibility "
        "4) Possible next features. Keep it under 180 words.\n\nJSON Summary:\n" + summary_json
    )

    try:
        # New OpenAI Python SDK style (responses API)
        response = client.responses.create(
            model=model,
            input=prompt,
            max_output_tokens=400,
        )
        # Extract first text segment
        for item in response.output:  # type: ignore[attr-defined]
            if item.get("type") == "output_text":
                return item["text"].strip()
        # Fallback if structure differs
        return json.dumps(response.model_dump(), indent=2)
    except Exception as e:  # pragma: no cover
        return f"[Insight generation failed: {e}]"


def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze an HTML file and optionally generate AI insights.")
    p.add_argument("html_file", type=Path, help="Path to local HTML file")
    p.add_argument("--model", default="gpt-4o-mini", help="OpenAI model name (default: gpt-4o-mini)")
    p.add_argument("--no-openai", action="store_true", help="Skip OpenAI insight generation even if key is set")
    p.add_argument("--json-only", action="store_true", help="Only output JSON summary (no prose text)")
    return p.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    if not args.html_file.exists():
        print(f"File not found: {args.html_file}", file=sys.stderr)
        return 1

    summary = summarize_html(args.html_file)
    print("=== Structured Summary (JSON) ===")
    print(json.dumps(asdict(summary), indent=2))

    if args.json_only:
        return 0

    use_openai = not args.no_openai
    if use_openai:
        try:
            insights = generate_insights(summary, model=args.model)
            print("\n=== AI Insights ===")
            print(insights)
        except Exception as e:
            print(f"\n[OpenAI skipped due to error: {e}]", file=sys.stderr)
    else:
        print("\n(OpenAI insight generation skipped)")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
