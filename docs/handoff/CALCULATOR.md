# Handoff: a simple calculator with an optional model plug-in

**Goal (Dennis, 2026-12-18):** a simple calculator in the Phosphor Modern theme, with a
plug-in to load a small GGUF model for complicated maths, which prints the steps for each
answer. Not started.

## The one design rule: the model never computes

Small language models get arithmetic wrong, confidently and unpredictably. A calculator
that is sometimes wrong is worse than no calculator. So:

- **Every number is computed by a deterministic maths engine,** never by the model.
- **The model's job is language:** turning "what's 15% off 80 dollars, then add 7% tax"
  into expressions, choosing a method for a harder problem, and explaining each step in
  plain words.
- **Each step shown is one the engine actually performed.** The model proposes
  "step: 80 × 0.85"; the engine evaluates it; the display shows the engine's result. If
  the model's stated result for a step differs from the engine's, the engine's is shown.
- If the engine cannot do what the model asked, the calculator says so. It never falls back
  to the model's own answer.

Suggested engine: **SymPy** (BSD-3-Clause, pure Python): exact fractions, algebra,
equation solving, calculus, unit-free and reliable. Read its licence into THIRD-PARTY.md
before adding it. Python's `decimal` and `fractions` cover the everyday mode.

## Without a model (the whole app, by default)

- Keypad and keyboard entry, the four operations, percent, memory, parentheses.
- A history tape: each line an expression and its result; click to reuse.
- Exact decimal arithmetic (0.1 + 0.2 shows 0.3), using `decimal`, not binary floats.
- A scientific row (powers, roots, trig, logs) that can be hidden.
- No network, no telemetry, nothing to load.

## With a model loaded (the plug-in)

- A text box: type a problem in words or as an expression.
- Output: numbered steps, each with the expression, the engine's result and one sentence
  of explanation, then the answer.
- The same two ways to load a model as Phosphor Docs plans (DECISIONS D7): a plug-in with its own
  llama.cpp, or a running Phosphor.
- Constrain the model's output to a small step format (a grammar or JSON schema, which
  llama.cpp supports) so it cannot wander.
- Evaluate model-written expressions only through the maths engine's own parser with a
  whitelist of functions. **Never `eval`.** A model's output is untrusted input.

## What carries over from Phosphor Docs

`ui/theme.py`, the repository shape, installer, licence set, test harness and the
no-network test (SUITE-PATTERNS.md). The engine layer and canvas do not apply: a calculator
needs no document engine, so it is a small app with a small download.

## First milestone

The no-model calculator, complete and tested, including a test that 0.1 + 0.2 = 0.3.
The plug-in comes second, with tests that feed it deliberately wrong model output and
check the display still shows the engine's numbers.
