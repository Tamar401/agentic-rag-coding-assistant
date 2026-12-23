"""In-memory semantic index of the project notes."""

import re
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOTE_FOLDERS = (".cursor", ".claude", ".kiro")


def split_sections(text: str) -> List[Dict[str, str]]:
    """Split Markdown into sections by heading, ignoring headings in code blocks."""
    sections = []
    path: List[str] = []
    body: List[str] = []
    in_code = False

    def flush() -> None:
        content = "\n".join(body).strip()
        if content:
            sections.append({"title": " > ".join(path), "body": content})
        body.clear()

    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        heading = None if in_code else re.match(r"(#{1,6})\s+(.+)", line)
        if heading:
            flush()
            level = len(heading.group(1))
            path[:] = path[: level - 1] + [heading.group(2).strip()]
        else:
            body.append(line)
    flush()
    return sections


class NotesIndex:
    """Embeds every section of the notes and finds the closest ones to a query."""

    def __init__(self, embedder, root: Path = PROJECT_ROOT):
        self.entries: List[Dict[str, Any]] = []
        for folder in NOTE_FOLDERS:
            for path in sorted((Path(root) / folder).glob("*.md")):
                for section in split_sections(path.read_text(encoding="utf-8")):
                    content = f"{section['title']}\n{section['body']}"
                    self.entries.append({
                        "tool": folder.lstrip("."),
                        "file": path.name,
                        "content": content,
                        "vector": embedder.generate_embedding(content),
                    })

    def search(self, vector: List[float], top_k: int = 3, min_score: float = 0.1) -> List[Dict[str, Any]]:
        """Return the top sections by cosine similarity (vectors are normalized)."""
        scored = []
        for entry in self.entries:
            score = _cosine(vector, entry["vector"])
            if score >= min_score:
                scored.append({
                    "tool": entry["tool"],
                    "file": entry["file"],
                    "content": entry["content"],
                    "score": round(score, 4),
                })
        return sorted(scored, key=lambda r: r["score"], reverse=True)[:top_k]


def _cosine(a: List[float], b: List[float]) -> float:
    norm = (sum(x * x for x in a) * sum(y * y for y in b)) ** 0.5
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0
