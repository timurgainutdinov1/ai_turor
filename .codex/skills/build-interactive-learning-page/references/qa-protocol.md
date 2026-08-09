# Browser QA and independent review protocol

## 1. First browser pass

Open the actual local `.html` file through `file://` in a real browser. Do not substitute code inspection for interaction.

Complete all of the following:

- follow the page from introduction through the final memory aid;
- activate every link, tab, button, input, slider, selector, step control, animation, pause, reset, and restart;
- try minimum, maximum, empty, repeated, and rapidly repeated actions where relevant;
- resize across wide, tablet, and 320 px mobile widths;
- navigate controls by keyboard and inspect visible focus;
- enable reduced motion or emulate it;
- inspect the console for errors and warnings;
- verify optional-library failure does not break the core interface;
- confirm formulas, labels, legends, units, and numerical outputs agree.

Exercise the quiz in separate clean attempts:

1. Submit with omitted answers.
2. Fully complete with a mixture of correct and incorrect answers.
3. Complete an all-correct or known-key scenario.
4. Press submit repeatedly after grading.
5. Start again and confirm total state reset.
6. Confirm no answer status, hints, feedback, or score appears before global submission.
7. Confirm every question receives feedback afterward and incorrect feedback does not reveal the answer.

## 2. Independent reviewer

Invoke a real separate subagent after the first full browser pass. Assign a reviewer who is both:

- a subject-matter expert in the lesson topic; and
- able to assess pedagogy, mathematical or visual correctness, interaction design, accessibility, and frontend behavior.

Give the reviewer the current `.html` file, original source material, audience, and both specification files. Do not give the reviewer your conclusions or expected answer. Require an independent full inspection and hands-on browser test.

For a specialized topic, explicitly assign the matching expert role and require verification against the original material and reliable primary or authoritative domain sources.

Require checks for:

1. source fidelity, factual accuracy, definitions, mechanisms, formulas, calculations, limitations, and misleading simplifications;
2. learning sequence, prerequisites, clarity, worked examples, transfer, and distinction from nearby concepts;
3. a concept-to-visualization inventory, including missing, decorative, misleading, or mathematically incorrect visuals;
4. all controls, step modes, animations, resets, repeat actions, and boundary cases;
5. all quiz rules, at least 20 questions, format variety, concept coverage, keys, scoring, feedback, incomplete/full/repeated/reset scenarios, and absence of premature disclosure;
6. rendered mathematics and agreement among notation, examples, code, and visuals;
7. `file://` operation, autonomy, dependency failure, and absence of server/build requirements;
8. 320 px layout, keyboard access, labels, focus, contrast, and reduced motion;
9. HTML structure, unique IDs, DOM references, handlers, timers, animation frames, resize behavior, and console cleanliness.

## 3. Reviewer response contract

Require exactly one of:

- `ЗАМЕЧАНИЙ НЕТ` only when the reviewer found no defect and completed the full review; or
- a structured list of every issue, each with severity, location, reason, and a concrete fix.

Do not accept conditional approval, silence, a partial review, or “looks good” as completion.

## 4. Revision loop

For every reported issue:

1. Reproduce or verify it.
2. Fix each confirmed defect surgically.
3. Re-run the relevant browser scenario.
4. Give the reviewer the complete updated artifact.
5. Request a fresh review of the entire page, not only changed areas.

Repeat until the reviewer explicitly returns `ЗАМЕЧАНИЙ НЕТ`.

## 5. Final completion gate

After approval, independently repeat the essential browser route, every interactive family, all quiz states, the 320 px layout, keyboard navigation, reduced motion, and console check.

If a new defect appears, fix it and restart the complete independent review cycle. Finish only when the reviewer approval and final browser pass both apply to the exact delivered file.
