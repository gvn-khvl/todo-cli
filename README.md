# todo-cli

[![tests](https://github.com/gvn-khvl/todo-cli/actions/workflows/tests.yml/badge.svg)](https://github.com/gvn-khvl/todo-cli/actions/workflows/tests.yml)

A simple command-line to-do app written in Python. It uses only the standard library, so there are no dependencies.

## Usage

Run it straight from the project folder:

```bash
python -m todo add Buy milk
python -m todo add Walk the dog
python -m todo add -p high Pay rent   # priority: high, normal (default) or low
python -m todo add --due tomorrow Call mom   # or --due 2026-12-31
python -m todo list
python -m todo list --sort priority
python -m todo list --overdue
python -m todo search milk
python -m todo done 1
python -m todo list --pending
python -m todo edit 2 Walk the dog to the park
python -m todo undo 1
python -m todo delete 2
python -m todo clear        # remove all finished tasks
```

Example output:

```
  1. [x]   Buy milk
  2. [ ]   Walk the dog
  3. [ ] ! Pay rent
```

`!` marks high priority and `-` marks low priority.

Tasks are saved to `~/.todo.json` by default. To use a different file, pass `--file`:

```bash
python -m todo --file work.json add Finish report
```

### Install as a command (optional)

```bash
pip install -e .
todo list
```

## Running tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
