# Route-Neutral Rewrite Rules

Use these rules when converting a reference video's content and original subtitles into an original narration for any downstream route.

## Goal

Preserve the useful content architecture, not the original expression. The rewritten script should feel like a new short lesson made from the same topic and learning goal.

The script should not behave like a school lecture by default. For knowledge, story, social, or practical topics, use the source material to train a way of thinking: make the viewer enter through a concrete hook, follow a clear reasoning path, and leave with a specific insight, question, reversal, reminder, or emotional aftertaste.

## What To Reuse

- The high-level topic and viewer problem.
- The explanation order when it is pedagogically useful.
- The role of sections such as hook, definition, example, workflow, caveat, recap.
- Approximate pacing and information density when the target duration is similar.

## What To Replace

- Exact wording, catchphrases, jokes, and sentence rhythm.
- Examples, metaphors, story characters, and specific analogies unless they are unavoidable facts.
- Persona, creator identity, voice, face, and visual identity.
- Any proprietary UI, screenshots, assets, or brand treatment not supplied by the user for reuse.

## Default Structure

For AI/tutorial/knowledge short videos, prefer:

1. Hook: create a concrete entry point in the first 3-5 seconds. A hook can be a specific question, counterintuitive judgment, life scenario, suspense, conflict, or clear point of view. It does not have to be a question.
2. Plain definition: explain the concept in one direct sentence.
3. New analogy or concrete example.
4. How it works: 2-4 memorable steps.
5. Reality check: what beginners usually misunderstand.
6. Close: choose the ending by topic. The ending can be a concrete interactive question, a philosophical takeaway, a reversal, a practical reminder, or a lingering emotional note.

Adjust this structure when the reference content clearly needs a different shape, but document the reason in `structure-comparison.md`.

## Topic-Aware Hook And Close

These rules are soft constraints. Prefer them by default, but weaken or skip them when the topic would be harmed by a forced hook or ending. If softened, document the reason in `structure-comparison.md`.

- Knowledge reasoning topics, such as math, probability, physics, logic, and technical concepts: use a concrete problem, counterintuitive judgment, or reasoning puzzle as the hook. The close can use a specific variant question, a thinking method, or a precise takeaway.
- Cognition and social topics, such as psychology, decision making, social behavior, and media literacy: use a life scene, mistaken intuition, or common blind spot as the hook. The close can be a philosophical takeaway, reality reminder, or cognitive-bias warning.
- Story, people, and history topics: use conflict, turning point, fate, choice, or era tension as the hook. The close can keep emotional aftertaste, human insight, or historical perspective; do not force an interactive question.
- Practical experience topics, such as work, business, tools, and life choices: use a concrete decision scene or pain point as the hook. The close can give a specific judgment rule, executable reminder, or concrete scenario question.

If the close is a question, it must be concrete, answerable, and discussable. Avoid abstract questions such as "what would you do next time" unless the next situation is explicitly named.

If the close is philosophical, it must grow directly from the video's content. Avoid generic elevation that could be pasted onto any topic.

## Originality Rules

- Reference subtitles are research notes, not a rewrite base. Do not convert them cue-by-cue into the new narration.
- Do not reuse more than one short phrase from the same reference segment.
- Change sentence rhythm by merging, splitting, reordering, or reframing where it improves clarity.
- Add one useful point not directly stated in the reference, such as a limitation, warning, rule of thumb, or practical next step.
- Treat the reference as a content architecture sample, not a script to paraphrase line by line.
- If a technical term must stay the same, explain it in new surrounding language.
- For technical/tutorial topics, replace the reference creator's distinctive demo path, code names, file names, capture/debug tools, UI walkthrough, and "proof" sequence. Build the new lesson around the user's own project, workflow, or a neutral original example.
- If a reviewer points out that the title, case, structure, or wording looks copied, do not patch locally with synonyms. Archive the current version and restart with a different title, central thesis, structure, example set, and visual plan.

Before handoff, create `originality_checklist.md` beside `rewrite.srt` with:

- reusable high-level topic and learning goal
- banned elements from the reference
- new title and thesis
- new example/case source
- planned scene count
- similarity-check notes

## Route Neutrality

- Do not include image prompts, camera directions, editing instructions, or bracketed production notes in the narration.
- Write spoken content that can work for Remotion information graphics, whiteboard video, or other visual routes.
- If a visual route would benefit from special treatment, put that note in `structure-comparison.md`, not in `rewrite.srt`.
