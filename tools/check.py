#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fail on broken relative links, private Google links or likely secrets."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = {
    "private Google Docs or Drive link": r"(docs|drive)\.google\.com/(document|drive|file)/",
    "AWS access key": r"\b(AKIA|ASIA)(?![0-9A-Z]{9}EXAMPLE\b)[0-9A-Z]{16}\b",  # AWS example keys are allowed
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "email address": r"\b(?<![\w.+-])(?!you[+@])[\w.+-]+@(gmail|yahoo|outlook|hotmail)\.com\b",  # you@... is a placeholder
    "account ID in an ARN": r"arn:aws:[\w-]*:[\w-]*:(?!123456789012|210987654321|111122223333|444455556666|(\d)\1{11}|017000801446)\d{12}:",
}
problems = []
for page in ROOT.rglob("*.md"):
    rel = page.relative_to(ROOT)
    if "node_modules" in rel.parts or "superpowers" in rel.parts:
        continue
    text = page.read_text(encoding="utf-8")
    for name, pattern in SECRETS.items():
        for m in re.finditer(pattern, text):
            problems.append(f"{rel}:{text.count(chr(10), 0, m.start()) + 1}: {name}")
    prose = re.sub(r"(?ms)^(`{3,}).*?^\1", "", text)
    prose = re.sub(r"`[^`\n]*`", "", prose)
    for target in re.findall(r"\]\(([^)\s]+)\)", prose):
        if re.match(r"(https?:|mailto:|#)", target):
            continue
        if not (page.parent / target.split("#")[0]).exists():
            problems.append(f"{rel}: broken link {target}")
import json
seo = json.loads((ROOT / "tools" / "seo.json").read_text(encoding="utf-8"))
for phase in json.loads((ROOT / "tools" / "guides.json").read_text(encoding="utf-8"))["phases"]:
    for key in [phase["dir"]] + [g["slug"] for g in phase["guides"]]:
        if key not in seo:
            problems.append(f"tools/seo.json: no title and description for {key}")
        elif len(seo[key]["title"]) > 60 or len(seo[key]["description"]) > 160:
            problems.append(f"tools/seo.json: title or description too long for {key}")
print("\n".join(problems) or "All checks passed.")
sys.exit(1 if problems else 0)
