# ARK Reasoning Lab — ARC-AGI Static Benchmark

## Scope

The first implementation provides a reproducible evaluator for ARC-AGI-1/2-style
static grid tasks. It keeps three research tracks separate:

- ARC-AGI-1/2: infer a grid transformation from example input/output pairs.
- ARC-AGI-3: interactive environments, exploration, memory and action planning.
- AI2 ARC Challenge: text-based multiple-choice science question answering.

Their scores must not be collapsed into a single ARC score.

## Included baseline

The D4 symbolic baseline searches eight grid transformations: identity, rotations,
reflections, transpose and anti-transpose. It also infers a consistent global
mapping from input colors to output colors. A program must explain every training
example exactly; otherwise, it abstains.

This is a narrow, interpretable baseline, not a claim to solve general ARC tasks.
It provides a reference point for future DSL synthesis, beam search, multi-agent
candidate generation and independent verification.

## Dataset format

The challenge file is a JSON object keyed by task ID. Every task contains train
and test arrays. Training pairs contain input and output grids. Test pairs contain
an input grid and may contain an output grid when the dataset is labelled.
Alternatively, provide a separate solutions JSON object keyed by task ID.

The solver callback receives only training examples and the current test input.
The expected test output is never passed to the solver.

## Run

After installing ARK:

~~~powershell
ark-arc --dataset .\data\arc\arc-agi_training_challenges.json --limit 100 --seed 42 --output .\results\arc-baseline.json
~~~

For separate solutions:

~~~powershell
ark-arc --dataset .\data\arc\arc-agi_test_challenges.json --solutions .\data\arc\arc-agi_test_solutions.json --output .\results\arc-test.json
~~~

Keep training, validation and hidden test data separate. Never tune the solver
against hidden test outputs.

## Report interpretation

- exact_accuracy: exact test-grid matches divided by labelled test cases.
- task_solve_rate: tasks for which every labelled test case was solved exactly.
- unlabelled_test_cases_skipped: challenge cases with no supplied expected output.

These are local measurements, not an official ARC Prize evaluation or certification.
