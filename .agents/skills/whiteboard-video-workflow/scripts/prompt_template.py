DEFAULT_WHITEBOARD_STYLE = (
    "Minimal hand-drawn educational whiteboard illustration, "
    "off-white paper background(#F6F1E3), dark gray sketch lines, orange as "
    "the only accent color(#CD6441), lots of negative space, Notion-like "
    "doodle aesthetic, faceless round-headed human figure, clean editorial "
    "composition, conceptual rather than literal, simple background. "
    "Use concise teaching-board text only when it helps comprehension: short "
    "Chinese labels, numbers, variables, arrows, axes, equations, and simple "
    "math or physics notation are allowed and should be large, legible, and "
    "spatially separated. Prefer diagrams, formulas, and labeled steps over "
    "decorative scenes. "
    "The overall mood is restrained, lucid, and emotionally calm. Keep the "
    "whole series visually consistent."
)

DEFAULT_EXCLUDED_IMAGE_CONTENTS = [
    "long paragraphs",
    "tiny unreadable text",
    "garbled text",
    "random letters",
    "decorative typography",
    "logos",
    "watermarks",
    "brand names",
    "photorealism",
    "3D render",
    "painterly texture",
    "high saturation",
    "complex scene",
    "photographic detail",
    "gore",
    "blood",
    "weapons",
    "sexual content",
    "political symbols",
    "religious symbols",
]


def build_whiteboard_prompt_prefix(extra_excludes=None):
    excludes = list(DEFAULT_EXCLUDED_IMAGE_CONTENTS)
    for item in extra_excludes or []:
        cleaned = item.strip()
        if cleaned and cleaned not in excludes:
            excludes.append(cleaned)
    negative_clause = "Absolutely avoid: " + ", ".join(excludes) + "."
    return f"{DEFAULT_WHITEBOARD_STYLE} {negative_clause} "


whiteboard_prompt_template = build_whiteboard_prompt_prefix()
