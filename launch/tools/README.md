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

## Other options

| Option | What it does |
| --- | --- |
| `--list` | Lists the existing ideas (date, id, title). Use it to avoid adding an idea twice. Add `--json` for JSON. |
| `--id abc123` | Sets a fixed id. Running the command again with the same id replaces that entry instead of adding a copy, which helps when importing. |
| `--html` | Treats the text as HTML instead of Markdown. The page keeps only headings, lists, quotes, bold, italic, links and code. |
| `--dry-run` | Prints what would be saved and saves nothing. It needs no password. |
| `--by "Name"` | Labels the entry "via Name" on the page. |

The page picks up new entries when it is opened, when its tab comes back into view, and every two
minutes while it is open. If the browser is saving at the same moment, both changes are kept.
