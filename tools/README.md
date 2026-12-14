# tools

## Hidden rants (`rants-hide.mjs`)

Some entries in the two "Daily Rants" sections of `exhibition.html` are hidden from the public. A hidden entry is not in the page at all: it is stored only as AES-GCM ciphertext in `<script id="hidden-rants">`, and the public header counts include only public entries. (The repo is public, so CSS or JS hiding would not be enough.)

The 256-bit key is in `~/.ranranli-rants-key` on Ranran's laptop (chmod 600). It is never committed. If it is lost, the hidden entries cannot be recovered, so keep a private backup.

```sh
node tools/rants-hide.mjs init                   # create the key file (once; never overwrites)
node tools/rants-hide.mjs hide 14.12.2026        # move that rant into the ciphertext (several dates allowed)
node tools/rants-hide.mjs unhide 14.12.2026      # put it back in public, in its old place
node tools/rants-hide.mjs list                   # date + first words of each hidden rant
node tools/rants-hide.mjs link                   # print the one-time unlock link
```

A date matches every rant with that date in both sections. Each run re-encrypts with a fresh IV and updates the header counts. Needs Node 19+ and no packages.

**Adding a hidden rant** (also for the Orca bot that adds rants): add the entry to `exhibition.html` as usual, then run `node tools/rants-hide.mjs hide DD.MM.YYYY` before committing. Never commit the plaintext of a hidden rant, even briefly: git history is public.

**Seeing hidden rants**: open the `link` URL (`exhibition.html#unlock=<key>`) once in your own browser. The key is stored in that browser's localStorage and removed from the address bar; hidden entries then appear in place, dashed amber with a "hidden · only you" badge. Open `exhibition.html#lock` to forget the key in that browser. The `#` part of a URL is never sent to the server.
