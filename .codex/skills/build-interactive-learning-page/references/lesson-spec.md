# Lesson page specification

## Contents

1. Content and pedagogy
2. Visual explanation
3. Interactive laboratories
4. Mathematics
5. Final assessment
6. Design, accessibility, and implementation

## 1. Content and pedagogy

- Cover every core idea in the supplied material deeply enough for the learner to use the page independently.
- Match language, pacing, examples, and assumed knowledge to the audience.
- Introduce intuition before formal definitions or formulas.
- Define new terms, notation, variables, units, and admissible values at first use.
- Include fully worked examples with intermediate steps.
- Explain causal mechanisms, applicability, limitations, edge cases, common mistakes, and misleading intuitions.
- Clearly distinguish source-backed material from useful supplementary explanation.
- Verify facts, definitions, calculations, examples, and internal consistency.
- End with a compact memory aid containing the main ideas, formulas, conditions, and practical takeaways.

## 2. Visual explanation

For every core concept, explicitly decide whether a diagram, graph, animation, trace, state map, decision tree, geometric view, scenario comparison, or experiment would materially improve understanding.

When visualization is useful:

- answer a specific learning question rather than decorate the page;
- connect it to nearby text, notation, and formulas;
- label axes, states, units, legends, and color encodings;
- show meaningful intermediate states and before/after or scenario comparisons;
- update immediately after learner input;
- add a short prediction task before manipulation;
- remain correct and legible on desktop and mobile.

Choose SVG for scalable diagrams, Canvas for dense or animated scenes, and HTML/CSS for structural or state-based explanations. Scale Canvas for device pixel ratio. Use a concise example or table when a visual adds no instructional value.

## 3. Interactive laboratories

Give each central mechanism that benefits from action its own non-duplicative laboratory. Where meaningful, provide:

- editable inputs and essential parameters;
- immediate visual and numerical updates;
- step-by-step mode with plain-language narration;
- play, pause, and reset controls;
- intermediate state, history, or trajectory;
- sensible defaults and safe handling of extremes;
- a complete return to the initial state;
- a prediction prompt before the experiment.

Give every control a visible label and keyboard access. Make repeated activation, resizing, restarting, pausing, and resetting deterministic. Clear timers and animation frames correctly.

## 4. Mathematics

- Render mathematics as real notation using MathJax, KaTeX, MathML, SVG, or an equally suitable method.
- Use inline `\( ... \)` and display `$$ ... $$` notation when using a LaTeX renderer.
- Preserve fractions, sums, indices, exponents, vectors, matrices, and systems in proper mathematical form.
- Before each important formula, explain its intuition.
- After it, define every new symbol, dimension, unit, and valid range.
- Connect it to a checked numerical example or interactive visualization.
- Keep the displayed formula, worked calculation, code, and visual output mutually consistent.

## 5. Final assessment

Create at least 20 substantive questions covering all important concepts. Use meaningful format diversity: single choice, multiple choice, at least one matching or ordering task, scenario analysis, and conceptual interpretation. Include numeric input when the topic contains applicable mathematics.

Assess causes, predictions, transfer to new situations, interpretation of formulas or visuals, error detection, comparison of similar ideas, small calculations, limitations, and applicability. Avoid rote recognition, ambiguity, patterned answer positions, and stylistic clues.

Enforce this state machine:

1. Before global submission, reveal no correctness, comments, hints, score, or solution.
2. Require every question. On incomplete submission, show a neutral message and mark only omissions.
3. Grade only after complete submission through one global submit action.
4. After submission, freeze or clearly lock the attempt and show a total plus feedback for every question.
5. For a correct response, briefly explain the reasoning.
6. For an incorrect response, provide a directional hint without naming the correct option or revealing an exact number, formula, or completed solution.
7. Ignore or safely handle repeated submission without silently changing the recorded result.
8. Provide “Пройти ещё раз” or an equivalent action that fully clears answers, omission markers, feedback, locks, and score.

Verify question keys, scoring, feedback accuracy, and full coverage against the concept map.

## 6. Design, accessibility, and implementation

- Create a coherent modern educational longread whose visual character fits the topic.
- Use comfortable text width, strong hierarchy, restrained contrast-safe color, section navigation with current-section state, and reading progress.
- Visually distinguish definitions, examples, formulas, warnings, tasks, hints, and laboratories without fragmenting the design.
- Support desktop, tablet, and widths down to 320 px.
- Provide hover, active, and visible focus states; semantic landmarks; control labels; and useful accessible names.
- Use ARIA and live regions only when they improve the experience.
- Honor `prefers-reduced-motion`.
- Produce one `.html` file that opens directly through `file://` in current browsers. Use the exact filename explicitly required by the caller. Otherwise derive a concise, descriptive kebab-case name from the lesson topic; do not choose `index.html` by default.
- Require no build, server, package manager, API key, or runtime content fetch.
- Keep dependencies minimal, version-pinned, tolerant of load failure, and incapable of transmitting learner data.
- Place source links in a dedicated section; do not use source pages as runtime content.
- Avoid console errors and warnings, duplicate IDs, broken DOM references, leaking handlers, and stale timers.
- Organize the code cleanly and add concise comments where non-obvious logic, state transitions, calculations, or animation lifecycles need explanation.
