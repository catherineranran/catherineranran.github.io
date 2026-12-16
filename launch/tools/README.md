# Adding research ideas from the command line

`add-idea.mjs` adds a dated entry to the **Research ideas** page of the launch pad
(`/launch/research-ideas/`) without a browser. It is meant for agents, for example one running on your own computer.

Privacy works the same way as in the browser. The script derives the encryption key from the
launch pad password, decrypts the vault, adds the idea, encrypts it again and saves it. Only
encrypted data leaves the machine. Nothing about the idea is written to this repository, to a log
or to a temporary file. Do not commit ideas, their text or the password anywhere in this repository.

## One-time setup

You need Node 20 or newer (`node -v`). The script uses no packages.

Store the launch pad password in a file outside the repository that only you can read:

```sh
mkdir -p ~/.config/ranranli-launch
printf '%s' 'THE-LAUNCH-PAD-PASSWORD' > ~/.config/ranranli-launch/password
chmod 600 ~/.config/ranranli-launch/password
```

To keep the password out of your shell history, open the file in an editor instead of using
`printf`. The script looks for the password in this order:

1. the `LAUNCH_PASSWORD` environment variable;
2. the file named by `LAUNCH_PASSWORD_FILE`;
3. `~/.config/ranranli-launch/password`.

It refuses to read a password file that is inside this repository. It warns you if other users can
read the file.

If Ranran changes the password in the launch pad settings, update the file too.

## Add an idea

Run this from the repository root:

```sh
node launch/tools/add-idea.mjs --title "Example idea" --by "Agent" --text "A short note in Markdown."
```

The text is Markdown. Headings (`#`, `##`), bulleted and numbered lists, `> quotes`,
`**bold**`, `*italic*`, `[links](https://…)` and bare URLs are converted. For longer text, read it
from a file or from stdin:

```sh
node launch/tools/add-idea.mjs --title "Longer idea" --by "Agent" --file idea.md
cat idea.md | node launch/tools/add-idea.mjs --title "Longer idea" --by "Agent"
```

The timestamp is the moment you run the command. To copy an older idea with its original date and
time, use `--at` (local time):

```sh
node launch/tools/add-idea.mjs --title "Older idea" --at "2026-11-03 14:20" --by "Agent" --file older-idea.md
```

On success the script prints one line, for example
`Added "Older idea" (2026-11-03 14:20, id m4t87p5s).`, and exits with code 0. On an error it prints a
message to stderr and exits with code 1.

## Mirror a Markdown file (`--sync`)

`--sync` makes the page match a Markdown file, one way: from the file to the page. Use it when the
ideas are kept in a document elsewhere and the page should follow it. `--by` is required.

```sh
node launch/tools/add-idea.mjs --sync ideas.md --by "Agent" --dry-run   # show the plan, save nothing
node launch/tools/add-idea.mjs --sync ideas.md --by "Agent"
cat ideas.md | node launch/tools/add-idea.mjs --sync - --by "Agent"
```

The file looks like this:

```markdown
# Anything before the first "## " heading is ignored

## Example entry
<!-- id: example-entry; at: 2026-11-03 14:20 -->
The body, in **Markdown**, converted the same way as `--text`.

## Another example
No comment line: the id comes from the heading, and the time is kept (or is now, for a new entry).
```

- Each `## ` heading starts an entry, and the heading text is its title. `## ` lines inside code
  fences do not count.
- The comment on the line right after a heading is optional and never shows on the page. `id` is
  4 to 40 letters, digits, `-` or `_`. `at` is local time, `YYYY-MM-DD HH:MM`. Either can be left out.
- Without an `id`, the id is made from the heading (`Another example` becomes `another-example`; a
  heading with too few Latin letters or digits gets a short hash). Renaming such a heading changes
  its id, so the old entry is removed and a new one is added with the time set to now. Give an entry
  an `id` comment to keep it stable when its title changes.
- Without an `at`, an existing entry keeps its time and a new entry gets the current time. An `at`
  in the same minute as the entry's current time does not count as a change.

What a run does:

- adds entries that are not on the page yet;
- replaces entries whose title, body or time changed, and leaves the others alone;
- removes entries whose "via" name equals `--by` and whose id is not in the file;
- never touches an entry with another "via" name or none, such as one written in the browser. If a
  heading's id is already used by such an entry, that heading is skipped and reported; give it
  another `id`.

It reads the vault once and saves at most once, and saves nothing when nothing changed. If the
browser saves at the same moment, the script loads the newer version and applies its changes to
that, so both are kept. The page follows the file, so an edit made in the browser to an entry via
the same name is replaced at the next sync if it differs from the file, and an entry deleted in
the browser comes back if it is still in the file.

It prints one line per change, then a summary, and exits with code 0:

```text
added    another-example  Another example
updated  example-entry  Example entry
removed  old-example  Old example
Synced: 1 added, 1 updated, 1 removed, 4 unchanged.
```

With `--dry-run` the summary starts with `Dry run, nothing saved:`. When nothing changed it starts
with `Already in sync:`. A file with no `## ` headings is refused (exit code 1), so an empty
or broken export cannot remove every entry; use `--delete` for that.

## Remove an entry (`--delete`)

```sh
node launch/tools/add-idea.mjs --list                 # find the id
node launch/tools/add-idea.mjs --delete abc123
```

It removes that one entry, whoever made it, and prints `Removed "Title" (id abc123).` With
`--dry-run` it only says what it would remove. An entry removed by `--sync` or `--delete` is
removed the same way as with the page's delete button, so other devices pick up the removal.

## Other options

| Option | What it does |
| --- | --- |
| `--list` | Lists the existing ideas (date, id, title). Use it to avoid adding an idea twice. Add `--json` for JSON. |
| `--id abc123` | Sets a fixed id. Running the command again with the same id replaces that entry instead of adding a copy, which helps when importing. |
| `--html` | Treats the text as HTML instead of Markdown. The page keeps only headings, lists, quotes, bold, italic, links and code. |
| `--dry-run` | Prints what would be saved and saves nothing. When adding it needs no password; with `--sync` and `--delete` it reads the vault. |
| `--by "Name"` | Labels the entry "via Name" on the page. Required with `--sync`. |

The page picks up new entries when it is opened, when its tab comes back into view, and every two
minutes while it is open. If the browser is saving at the same moment, both changes are kept.

## Tests

The tests run the script against a mock vault on this machine and never reach the real launch pad:

```sh
node --test launch/tools/
```
