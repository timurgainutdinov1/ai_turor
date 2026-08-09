---
name: build-interactive-learning-page
description: Create a self-contained single-file interactive educational page from a topic, article, notes, document, link, or supplied text. Use when Codex must turn source material into a topic-named `.html` tutorial, lesson, interactive longread, visual explainer, learning lab, or browser-based course with pedagogical sequencing, meaningful visualizations, interactive experiments, mathematical notation when relevant, and a rigorously validated final quiz.
---

# Build Interactive Learning Page

Create one polished `.html` page that teaches the topic without requiring the learner to consult the source material. Use an exact output filename when the caller supplies one; otherwise derive a topic-named file. Make every visual and interaction serve a specific learning objective.

## Load the specification

Read both references completely before planning or coding:

- [lesson-spec.md](references/lesson-spec.md) — content, visualization, interaction, mathematics, quiz, design, and implementation requirements.
- [qa-protocol.md](references/qa-protocol.md) — browser testing, independent subject-matter review, revision loop, and completion gate.

Treat both files as mandatory acceptance criteria.

## Follow the workflow

### 1. Establish the learning brief

- If no topic or source is available, ask the user for the topic and source material such as a link, article, notes, document, or pasted text.
- If the topic, source material, and audience are already clear, start without asking questions.
- If only a topic is supplied, ask for the target audience, then collect sufficient material from reliable sources.
- If a source is supplied without an audience, infer a conservative audience only when the source makes it unambiguous; otherwise ask one concise question.
- Use the language requested by the user; otherwise follow the source or conversation language.
- Record the topic, audience, assumed prerequisites, source-backed claims, and any supplementary explanations.
- Distinguish source content from added context. Never attribute an added claim to the source.

### 2. Build a concept map before implementation

Extract:

- learning outcomes;
- prerequisites;
- core concepts and their dependency order;
- definitions, formulas, algorithms, mechanisms, examples, limitations, and common misconceptions;
- likely learner bottlenecks;
- concepts that benefit from visual or interactive explanation;
- evidence needed for factual or mathematical claims.

For every core concept, decide:

1. What should the learner be able to explain or do?
2. What intuition must come first?
3. What formalism follows?
4. What worked example demonstrates it?
5. What visual question should the page answer?
6. What action or prediction could make the learner test the idea?
7. How will the final quiz assess transfer rather than recall?

Do not begin coding until every core concept has a place in this map.

### 3. Design the instructional route

Order the page from intuition and concrete examples toward definitions, formulas, algorithms, edge cases, applications, and assessment. Introduce every prerequisite before it is used.

Use a repeated learning cycle when appropriate:

1. Pose a question or prediction.
2. Explain the intuition.
3. Let the learner manipulate a meaningful parameter.
4. Show intermediate states, not only the final result.
5. Connect the observation to formal language or mathematics.
6. Work through a complete example.
7. Contrast a misconception, boundary case, or failure mode.
8. Ask for a short application or interpretation.

End with a compact reference card summarizing the main ideas, formulas, conditions, and practical conclusions.

### 4. Implement the page

- Create or update one `.html` file in the accessible working directory. Use the exact filename explicitly required by the caller. Otherwise derive a concise, descriptive kebab-case filename from the lesson topic, for example `neural-network-basics.html`; do not choose the generic name `index.html` by default.
- Keep authored HTML, CSS, JavaScript, data, lesson text, and original graphics in that file.
- Prefer semantic HTML, inline CSS, inline vanilla JavaScript, SVG, Canvas, and native controls.
- Use only a minimal, version-pinned CDN dependency when it materially improves mathematical rendering, visualization, or accessibility and works under `file://`.
- Make the core lesson and interface remain understandable if an optional dependency fails.
- Keep quiz questions and answer logic in a clear data structure where practical, while preventing feedback or answer disclosure before submission.
- Build responsive behavior from 320 px upward and support keyboard use, visible focus, sufficient contrast, and reduced motion.
- Avoid deployment, a build system, package installation, a server, API keys, or dynamic source-page loading unless the user explicitly changes the deliverable.

### 5. Verify, review, and iterate

Follow [qa-protocol.md](references/qa-protocol.md) exactly.

- Open the page as a local file in a real browser.
- Use the available browser-control skill or browser automation tool and follow its instructions; do not approximate interaction testing from code alone.
- Exercise the complete learning route, all controls, boundary cases, animations, resets, quiz flows, and mobile layout.
- Invoke a real independent reviewer subagent with subject-matter expertise appropriate to the topic.
- Give the reviewer the current `.html` file, source material, audience, and the full specification.
- Fix every confirmed defect and request a full review of the entire updated result.
- Continue until the reviewer explicitly returns `ЗАМЕЧАНИЙ НЕТ`.
- Perform a final browser pass after approval. If it reveals a defect, fix it and restart the complete review cycle.

Do not treat silence, a partial review, or an untested code inspection as approval.

## Return the deliverable

In the final response:

- link to the finished `.html` file;
- state the audience and topic in one line;
- briefly list the browser scenarios, responsive checks, quiz flows, and review gate completed;
- do not paste the full source when the file is already accessible.

Do not claim completion unless every acceptance criterion in both reference files has been verified.
