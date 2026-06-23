#!/usr/bin/env python3
"""
Quantitative news-quality analyzer.

Usage:
    python reporting/news-quality/analyze.py article.txt
    python reporting/news-quality/analyze.py article.txt --lang en-US --output metrics.json

Outputs JSON with objective metrics. Claude reads this alongside the article
to perform qualitative analysis and compile the final report.
"""

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import textstat
    HAS_TEXTSTAT = True
except ImportError:
    HAS_TEXTSTAT = False

try:
    import language_tool_python
    HAS_LT = True
except ImportError:
    HAS_LT = False


# ── Sentence splitter ─────────────────────────────────────────────────────────

def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]


# ── Basic counts ──────────────────────────────────────────────────────────────

def basic_counts(text: str) -> dict:
    sentences = split_sentences(text)
    words = text.split()
    paragraphs = [p.strip() for p in re.split(r'\n{2,}', text) if p.strip()]
    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "avg_words_per_sentence": round(len(words) / max(len(sentences), 1), 1),
        "length_flag": (
            "too_short" if len(words) < 200 else
            "too_long"  if len(words) > 1200 else
            "ok"
        ),
    }


# ── Readability ───────────────────────────────────────────────────────────────

def readability_metrics(text: str) -> dict:
    if not HAS_TEXTSTAT:
        return {"error": "textstat not installed — pip install textstat"}
    fk = round(textstat.flesch_kincaid_grade(text), 1)
    ease = round(textstat.flesch_reading_ease(text), 1)
    avg_sent = round(textstat.words_per_sentence(text), 1)
    return {
        "flesch_kincaid_grade": fk,
        "flesch_reading_ease": ease,
        "avg_sentence_length": avg_sent,
        "fk_grade_flag":       "ok" if fk <= 10 else "too_complex",
        "avg_sentence_flag":   "ok" if avg_sent <= 20 else "too_long",
    }


# ── Passive voice ─────────────────────────────────────────────────────────────

_PASSIVE_RE = re.compile(
    r'\b(was|were|is|are|been|being|be)\s+\w+ed\b',
    re.IGNORECASE,
)

def passive_voice(text: str) -> dict:
    sentences = split_sentences(text)
    flagged = [s for s in sentences if _PASSIVE_RE.search(s)]
    pct = round(len(flagged) / max(len(sentences), 1) * 100, 1)
    return {
        "passive_count": len(flagged),
        "passive_pct": pct,
        "passive_flag": "ok" if pct <= 15 else "too_high",
        "passive_examples": flagged[:5],
    }


# ── Source attribution ────────────────────────────────────────────────────────

_NAMED_RE = re.compile(
    r'(?:according to|said|told|confirmed|explained|added|noted)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})'
    r'|([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\s+(?:said|told|confirmed|explained|added|noted)',
    re.MULTILINE,
)
_UNNAMED_RE = re.compile(
    r'\b(a source|an official|a spokesperson|sources|officials|insiders|an insider|a witness)\b',
    re.IGNORECASE,
)
_TITLE_RE = re.compile(
    r'\b(minister|director|officer|professor|doctor|dr\.|mr\.|mrs\.|ms\.|datuk|tan sri|dato|senator|secretary)\b',
    re.IGNORECASE,
)
_EXPERT_RE = re.compile(
    r'\b(professor|lecturer|researcher|analyst|economist|consultant|academic|expert|specialist)\b',
    re.IGNORECASE,
)
_DOC_RE = re.compile(
    r'\b(report|study|statement|data|statistics|survey|poll|document|minutes|record)\b',
    re.IGNORECASE,
)

def source_analysis(text: str) -> dict:
    named_raw = _NAMED_RE.findall(text)
    named = sorted({(m[0] or m[1]).strip() for m in named_raw if (m[0] or m[1]).strip()})
    unnamed = _UNNAMED_RE.findall(text)
    total = len(named) + len(unnamed)
    named_pct = round(len(named) / max(total, 1) * 100, 1)
    diversity = {
        "official": len(_TITLE_RE.findall(text)),
        "expert":   len(_EXPERT_RE.findall(text)),
        "witness":  len([u for u in unnamed if "witness" in u.lower()]),
        "document": len(_DOC_RE.findall(text)),
    }
    return {
        "named_sources": named,
        "named_count": len(named),
        "unnamed_count": len(unnamed),
        "unnamed_raw": list({u.lower() for u in unnamed}),
        "named_pct": named_pct,
        "named_pct_flag": "ok" if named_pct >= 50 else "too_few_named",
        "diversity": diversity,
    }


# ── Grammar check ─────────────────────────────────────────────────────────────

def grammar_check(text: str, lang: str = "en-US") -> dict:
    if not HAS_LT:
        return {"error": "language_tool_python not installed — pip install language-tool-python"}
    tool = language_tool_python.LanguageTool(lang)
    matches = tool.check(text)
    by_cat: dict[str, list] = {}
    for m in matches:
        cat = getattr(m, "category", "UNKNOWN")
        rule_id = getattr(m, "rule_id", None) or getattr(m, "ruleId", "?")
        by_cat.setdefault(cat, []).append({
            "rule": rule_id,
            "message": m.message,
            "context": text[max(0, m.offset - 20): m.offset + m.error_length + 20].strip(),
            "suggestions": list(m.replacements)[:3],
        })
    tool.close()
    return {
        "total_errors": len(matches),
        "by_category": by_cat,
    }


# ── Lead / 5W1H ───────────────────────────────────────────────────────────────

_WHO_RE    = re.compile(r'\b([A-Z][a-z]+ [A-Z][a-z]+|[Tt]hey|[Hh]e|[Ss]he|[Tt]he \w+)\b')
_WHEN_RE   = re.compile(
    r'\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday'
    r'|January|February|March|April|May|June|July|August|September|October|November|December'
    r'|\d{1,2}\s+\w+|\btoday\b|\byesterday\b|\bon\s+\w+day\b)',
    re.IGNORECASE,
)
_WHERE_RE  = re.compile(r'\b(in|at|from|near)\s+[A-Z][a-z]+', re.IGNORECASE)
_WHAT_RE   = re.compile(r'\b(said|announced|revealed|confirmed|reported|launched|arrested|signed|approved)\b', re.IGNORECASE)
_WHY_RE    = re.compile(r'\b(because|due to|as a result|following|after|in order to|amid|over|citing)\b', re.IGNORECASE)

def lead_analysis(text: str) -> dict:
    paragraphs = [p.strip() for p in re.split(r'\n{2,}', text) if p.strip()]
    # Skip a short headline-style first paragraph (≤15 words, no terminal period)
    if paragraphs and len(paragraphs[0].split()) <= 15 and not paragraphs[0].endswith('.'):
        lead = paragraphs[1] if len(paragraphs) > 1 else paragraphs[0]
    else:
        lead = paragraphs[0] if paragraphs else text[:500]
    checks = {
        "who":     bool(_WHO_RE.search(lead)),
        "when":    bool(_WHEN_RE.search(lead)),
        "where":   bool(_WHERE_RE.search(lead)),
        "what":    bool(_WHAT_RE.search(lead)),
        "why_how": bool(_WHY_RE.search(lead)),
    }
    answered = sum(checks.values())
    word_count = len(lead.split())
    return {
        "lead_text": lead[:400],
        "lead_word_count": word_count,
        "lead_length_flag": "ok" if word_count <= 35 else "too_long",
        "5w1h": checks,
        "5w1h_answered": answered,
        "5w1h_flag": "ok" if answered >= 4 else "incomplete_lead",
    }


# ── Orphan claims (sentences with no attribution) ─────────────────────────────

_ATTR_RE = re.compile(
    r'\b(according to|said|told|confirmed|reported|stated|noted|added|revealed|announced|claimed)\b',
    re.IGNORECASE,
)
_STAT_RE = re.compile(r'\b(\d[\d,]*%?|\d+\s*(million|billion|thousand))\b')

def orphan_claims(text: str) -> dict:
    sentences = split_sentences(text)
    orphans = [
        s for s in sentences
        if _STAT_RE.search(s) and not _ATTR_RE.search(s)
    ]
    return {
        "orphan_count": len(orphans),
        "orphan_examples": orphans[:5],
    }


# ── AP Style spot-checks ──────────────────────────────────────────────────────

_AP_DATE_BAD  = re.compile(r'\b(January|February|March|April|June|July|August|September|October|November|December)\s+\d', re.IGNORECASE)
_AP_DATE_GOOD = re.compile(r'\b(Jan\.|Feb\.|Mar\.|Apr\.|Jun\.|Jul\.|Aug\.|Sep\.|Oct\.|Nov\.|Dec\.)\s+\d')
_AP_NUM_BAD   = re.compile(r'\b([1-9])\b(?!\s*[\.,])')  # single digits that should be spelled out

def ap_style_flags(text: str) -> dict:
    issues = []
    long_months = _AP_DATE_BAD.findall(text)
    if long_months:
        issues.append(f"Spell months as abbreviations in news dates: {set(long_months)}")
    return {"issues": issues, "issue_count": len(issues)}


# ── Main ──────────────────────────────────────────────────────────────────────

def analyze(article_path: str, lang: str = "en-US") -> dict:
    text = Path(article_path).read_text(encoding="utf-8")
    return {
        "source_file": str(article_path),
        "language": lang,
        "basic":       basic_counts(text),
        "readability": readability_metrics(text),
        "passive":     passive_voice(text),
        "sources":     source_analysis(text),
        "grammar":     grammar_check(text, lang),
        "lead":        lead_analysis(text),
        "orphans":     orphan_claims(text),
        "ap_style":    ap_style_flags(text),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="News quality quantitative analyzer")
    parser.add_argument("article", help="Path to article .txt file")
    parser.add_argument("--lang", default="en-US", help="LanguageTool locale (en-US, en-GB, ms)")
    parser.add_argument("--output", help="Write JSON to this path instead of stdout")
    args = parser.parse_args()

    if not Path(args.article).exists():
        print(f"Error: file not found — {args.article}", file=sys.stderr)
        sys.exit(1)

    result = analyze(args.article, args.lang)

    if args.output:
        Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"Metrics → {args.output}", file=sys.stderr)
    else:
        print(json.dumps(result, indent=2))
