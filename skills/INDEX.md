# Skill catalog

These are reusable Kestrel procedures, stored centrally. Read the description and
load only the matching `SKILL.md`. They depend on the surrounding repository and
are not standalone installed host plugins.

| Skill | Trigger |
| --- | --- |
| [kestrel-recall](kestrel-recall/SKILL.md) | Begin or resume a project task; retrieve relevant shared context |
| [kestrel-remember](kestrel-remember/SKILL.md) | Save a useful lesson, decision, project profile, or resumable handoff |
| [kestrel-html-conformance](kestrel-html-conformance/SKILL.md) | Lesson 1: create, edit, generate, or ship HTML; validate final artifacts with the official Nu Html Checker and require a verified zero-error gate |

## Core mathematics (independent curriculum)

Load **only** the relevant module; consult [the mathematics curriculum](../docs/MATH_CURRICULUM.md) for dependencies, assumptions, and the deferred audio integration plan.

| Skill | Trigger |
| --- | --- |
| [math-numerical-analysis](math-numerical-analysis/SKILL.md) | Floating point, error budgets, cancellation, overflow, conditioning and precision |
| [math-verification](math-verification/SKILL.md) | Independent numerical oracles, analytic fixtures, invariants, error bounds and regression evidence |
| [math-dimensional-analysis](math-dimensional-analysis/SKILL.md) | Physical quantities, units, rates, scaling, sample time and dimensional consistency |
| [math-linear-algebra](math-linear-algebra/SKILL.md) | Vectors, matrix operations, coordinate transforms, solves and conditioning |
| [math-complex-numbers](math-complex-numbers/SKILL.md) | Complex arithmetic, polar representations, conjugates, Euler exponentials and phasors |
| [math-probability-statistics](math-probability-statistics/SKILL.md) | Sampling, estimators, distributions, variability and uncertainty |


## PixiJS v8 — official upstream skill package

Choose the entry that matches the task. Follow its links to the relevant
topic references. For scenes that combine 2D and 3D, use the PixiJS v8
references for application setup, assets, and 2D display objects.
[PixiJS upstream provenance](../third_party/pixijs-skills/UPSTREAM.md)

| Skill | Trigger |
| --- | --- |
| [pixijs](pixijs/SKILL.md) | PixiJS v8 application setup, assets, scenes, graphics, and renderers |
| [pixijs-3d](pixijs-3d/SKILL.md) | `@pixi/3d` views, models, lighting, cameras, and 2D integration |

Add future procedures here as they become useful. Keep project-specific recipes
explicit about their applicability and verified revision. A skill may suggest a
method; it does not supply permission to execute it or override project instructions.
