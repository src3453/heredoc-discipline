# Heredoc Discipline Skill

Portable agent skill for generating and validating shell heredocs.

## Contents

- `SKILL.md` — agent-facing mandatory policy and workflow.
- `scripts/check_heredoc.py` — conservative static checker (Python 3.9+; standard library only).
- `references/examples.md` — correct and incorrect examples.
- `tests/test_checker.py` — unit tests for supported checker behavior.

## Install

Copy the `heredoc-discipline/` directory into the agent's supported skills directory. The exact directory and activation mechanism depend on the agent runtime. Ensure the agent can read `SKILL.md` and can execute the checker script.

## Use

```sh
python3 /path/to/heredoc-discipline/scripts/check_heredoc.py script.sh
bash -n script.sh
```

Run the checker's tests:

```sh
python3 -m unittest discover -s tests -v
```

## Important limitation

The checker is a conservative helper, not a complete Bash parser. It covers common heredoc declarations and delimiter mistakes, but complex shell grammar, unusual quoting, process substitutions, and shell-specific extensions may exceed its parser. Pair it with the actual target shell's syntax checker and review the exact bytes passed to the shell. A PASS is not proof that a command is safe or semantically correct.
