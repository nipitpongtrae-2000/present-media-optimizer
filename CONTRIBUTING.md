# Contributing

## Layout
- `pmo/` the Python package (renderer, editor, checks, HTML preview); built-in themes in `pmo/themes/`, deck template in `pmo/templates/`
- `.claude-plugin/` plugin manifest + marketplace file (this repo is both)
- `commands/`, `agents/`, `skills/` what the plugin adds to Claude Code (`/pmo:new-deck` ...)
- `bin/pmo` launcher: makes `~/.pmo/venv` on first run, then runs the package next to it
- `decks/` example decks · `bench/` token benchmark (simulated + live via `claude -p`)

Don't add a top-level `themes/` folder: Claude Code reads that name as UI colour themes in a plugin.

## Work on it
```bash
pip install -e .                 # `pmo` on PATH from this checkout
claude --plugin-dir .            # Claude Code with this checkout loaded as the plugin
claude plugin validate .         # check the manifests
python bench/sim.py              # simulated token benchmark
python bench/live.py --cases 1-sales-review --model sonnet   # real tokens via claude -p (signed-in Claude Code)
python bench/intent/run.py --self-test                     # intent eval scorer check, no Claude
python bench/intent/run.py --model sonnet                  # 64 Thai edit requests: right target? right change? asked when unclear?
```
Run `pmo check <deck>` on `decks/example` and `decks/mockco-q3` after renderer changes.
