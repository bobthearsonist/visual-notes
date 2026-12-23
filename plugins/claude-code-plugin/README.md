# Visual Notes — agent plugin

The agent side of the Visual Notes concept-map system, in the Claude Code plugin
format. Claude Code and GitHub Copilot CLI both load it. The companion
**Obsidian plugin** renders the graphs and can also extract them on its own (see
[`../obsidian-plugin/README.md`](../obsidian-plugin/README.md)); this plugin is for
when an agent authors and pins a graph itself.

It ships:

- `skills/visual-notes`: how to author a `{basename}-overview.json` sidecar.
- `commands/obsidian-visual-summary-agent` and `obsidian-visual-summary-plugin`:
  draw a note's graph from the agent's context, or ask the Obsidian plugin to
  extract it.
- A PreToolUse hook: when an agent writes or edits an `-overview.json` sidecar,
  `regenerate.py` conforms the content to the plugin's strict schema and pins it
  before the tool writes it, so the `visual-notes` fence renders the agent's graph.
  The file is written once, which keeps sync clients from reading it between two
  writes. The hook makes no permission decision; your own rules still apply.
- A PostToolUse hook that checks the written sidecar and rewrites it only if it
  still doesn't conform, for example in a client that ignores rewritten tool input.

Both hooks need `python` on `PATH`.

## Install

Add a marketplace that lists this plugin, then install it. For the
`bobthearsonist` marketplace:

```text
/plugin marketplace add bobthearsonist/ai
/plugin install visual-notes@bobthearsonist
```

Copilot CLI: `copilot plugin marketplace add bobthearsonist/ai`, then
`copilot plugin install visual-notes@bobthearsonist`.

## Configure which folders the hooks act on

By default the hooks act on any `-overview.json` inside an Obsidian vault. To
limit it to your daily and session note folders, point the Obsidian plugin's
**Agent config file** setting at a YAML or JSON file with an `obsidian:` block:

```yaml
obsidian:
  vault_path: /path/to/Obsidian   # root folder holding every vault
  default_vault: Main             # vault a context uses unless it sets `vault`
  contexts:
    work:
      vault: Main                 # optional
      daily_folder: Daily Notes
      ai_session_folders:
        - AI Sessions
```

Without `default_vault`, `vault_path` is treated as the vault itself (the older
single-vault form). The hooks find the vault from the sidecar's own path, read that setting from the
vault's plugin settings, and read the folders from the file. Keep the file
outside the vault and outside any published repo: it describes one machine. YAML
needs PyYAML or `yq`.

Claude Code users can switch the hooks off with the plugin's
`visual_notes_enabled` option.

## Test

```bash
python3 -m unittest discover -s plugins/claude-code-plugin/test
```

## License

MIT — see [`../../LICENSE`](../../LICENSE).
