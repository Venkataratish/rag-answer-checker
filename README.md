# RAG Answer Checker

A RAG answer can sound right and still be wrong. The citation might
not exist. The number might not be in the source. Or the model
answers a question the documents never covered.

I built this small checker to catch those easy failures before a
human has to read every answer.

> **Current status:** Version 1 is plain Python with no third-party
> dependencies and no judge model. The sample cases in `data/` are
> fictional, and four of the six answers are wrong on purpose so the
> checker has something to catch. This is not a benchmark.

## Live demo

Try it in the browser:
https://venkataratish.github.io/projects/rag-answer-checker/

Pick a sample case, edit the answer, and run the check. Try changing
30 days to 90 days in the first case. The words still look grounded,
but the number check catches it.

## What it checks

```text
question + sources + answer + citations
  -> abstention: did it say "I don't know" only when it should?
  -> has citation: a real answer must cite something
  -> citations exist: cited ids must be real sources
  -> grounded: enough answer words must appear in the cited source
  -> numbers supported: every number must be in the cited source
  -> plain PASS / FAIL report per case
```

The number check is my favourite. Word overlap alone would pass
"return within 90 days" because most words match. The number is
the part that hurts a real customer.

## Run it

Python 3.11 or newer. No third-party dependencies.

```bash
PYTHONPATH=src python -m rag_answer_checker
```

On the fictional sample set it prints 2/6 passed: the good answer
and the honest abstention. The other four fail for the reason each
one was built.

## Run tests

```bash
python -m unittest discover -s tests -v
```

14 tests cover good answers, wrong numbers, missing and made-up
citations, unsupported claims, abstention both ways, and the
overlap threshold. CI runs the same suite on every push.

## What does not work yet

- Word overlap is blunt. A correct reworded answer can score low,
  and a wrong answer using source words can score high.
- No meaning check. Negation like "cannot return" vs "can return"
  slips through.
- One threshold for everything. Real use needs tuning per dataset.
- No judge model or embeddings yet. I wanted the cheap checks first,
  because they are fast, free, and easy to explain.

Next step for me: run this on answers from my Enterprise RAG
Assistant and see which checks fire on real output.

## Project structure

```text
data/sample_cases.json        Fictional cases (labelled, some wrong on purpose)
demo/index.html               Browser demo, same rules in JavaScript
src/rag_answer_checker/       Checks and the CLI report
tests/test_checker.py         14 unit tests
```
