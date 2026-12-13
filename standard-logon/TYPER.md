# The typer: writing scripts, checking them, and fixing them when they go wrong

`typer.py` types a script into whichever window has focus, one block at a time, each time you tap Right Ctrl. It lives at `/home/utilities/typer/typer.py`. This handbook is the reference for writing scripts for it and the recovery guide for when a run goes wrong. Where something is a theory and not yet proven, it says so.

## 1. What typer does, exactly

Read from `typer.py` itself:

- A script is split into **blocks** by blank lines. Each tap of Right Ctrl types one block.
- Before **every typed line except the very first of the run**, typer sends Escape, Enter, then Shift+Home, then types the line (with its own leading spaces) over whatever Shift+Home selected. That clears the indent VS Code added after Enter, so lines don't stack up.
- So **typer always opens a new line itself**. You never press Enter, with one exception: the first block of a run has no opening Enter. Press Enter yourself before that tap (and Backspace too, if the file auto-indents).
- An **`[[overwrite]]`** block never sends the opening Enter, so it types straight into whatever you have selected. That is how a line is replaced.
- A **`[[new]]`** block (patched typer, 12 Dec) never sends the opening Enter either. It is for a whole new file typed into an empty editor, so the file does not start with a blank line.
- A **`[[replace:N]]`** block (patched typer, 13 Dec) selects the next N whole lines for you, types over them, and presses Enter at the end. It replaces a block of lines with no manual selection. Between selecting and typing it waits 1.5 seconds so the viewer can see the highlighted lines that are about to go (`--replace-delay MS` changes it, `0` turns it off, Space skips it). A `[[replace:N]]` with no lines under it deletes the N lines.
- Typer switches your keyboard layout to `us` while it runs and back to `gb` at the end, because ydotool assumes US keys.
- It listens for the Right Ctrl tap on the raw keyboard device, so the tap works whichever window has focus, and the typed text goes to that same window.

## 2. The script format

| Item | Meaning |
| --- | --- |
| a blank line | ends the block. A line of only spaces also counts as blank. |
| `[[code]]` | first line of a block: type it. The default if there is no tag. |
| `[[overwrite]]` | type into the current selection (no opening Enter). |
| `[[new]]` | like `[[code]]` but with no opening Enter: for a whole new file in an empty editor. |
| `[[replace:N]]` | replace N whole lines, starting at the line the cursor is on. Typer does the selecting (Ctrl+L, N times). With no lines under the tag, it deletes the N lines. |
| `[[narrate]]` | typed as comments (in `edit` mode). Do not use it in a script you check with `diff`. |
| `[[break]]` | a blank line **inside** a block. |
| `[[pause:N]]` | from here on, pause N milliseconds after every typed line. `[[pause:0]]` turns it off. Space skips one wait. |
| `[[with]]` | inside an overwrite block: text before it is never typed (display only), text after it is typed. |

Run it with `--no-block-separator`, otherwise typer adds a blank line before every block:

```
python3 /home/utilities/typer/typer.py --no-block-separator script.txt
```

## 3. The recipes

1. **New file:** one `[[new]]` block with the whole file. Create the empty file first (`touch`), open it, click in, tap. (With the old typer, or with `[[code]]`, the file starts with a blank line: remove it with Ctrl+Home then Delete.)
2. **Insert lines:** one `[[code]]` block. Put the cursor at the **end of the line above** where the new lines go (click the line, press End), then tap. Typer opens the new line below.
3. **Change one line (the red-line pair):** two `[[overwrite]]` blocks.
   - Block A is the old line, with a red prefix (`#-` in Python, text and `.env` files; `//-` in JavaScript and Vue). Select the old line (Home, then Shift+End) and tap. The old line comes back in red, so viewers see what is being replaced.
   - Block B is the new line. Select the same line again and tap.
   - Nothing may happen between selecting and tapping: **any click or other key cancels the selection**, and the text is then typed at the end of the line instead of replacing it.
4. **Replace a block of lines:** one `[[replace:N]]` block, N being the number of OLD lines. Click anywhere on the first old line, then tap. The old lines are highlighted for 1.5 seconds, then vanish and the new ones appear. Afterwards the cursor sits at the start of the line that followed, so click where the next block belongs before tapping again. The new block may be shorter or longer than N.
5. **Delete lines:** a bare `[[replace:N]]` (nothing under it, then a blank line). Click on the first line to delete, then tap.

The generator does not write `[[replace:N]]` yet. It still produces the red-line pairs and `DELETE` markers (recipe 3, and delete by hand), which work but are slower on camera.

`[[replace:N]]` was tested on 13 Dec in a scratch file, with the red selection colour and the default 1.5 second wait (which felt right: long enough to read, not tedious): replace 4 lines with 1, replace 1 line with 1, delete 2 lines. The result matched the expected file exactly. Not yet tried: with `[[pause:N]]` active, in a `.vue` file, or with N larger than the lines left in the file.

Things that bite when writing a script by hand:
- A blank line inside code must be `[[break]]`, or the block ends there.
- Leading spaces matter and are typed as written. Don't use tabs.
- Tags are only recognised on the first line of a block.
- A line that is only spaces ends the block, even inside code.

## 4. Writing a script: the method

1. The **committed code** at the end of the chunk is the truth. The starting point is the previous chunk's tag.
2. Turn the difference into blocks. By hand: one block per run of changed lines. By tool: `mkscript.py` does this from a diff (new file = one block; inserted run = one block with an anchor; changed line = a red pair, matched by similarity; blank = `[[break]]`).
3. **Replay it in a simulator** that mimics typer and check the result is byte-identical to the committed files. This catches script mistakes before you ever touch the keyboard. (The simulator is in `mkscript.py`; it does not model VS Code.)
4. Write a **run sheet**: for every block, the file, the line to click, and what it types. Mark every change of file "(open it first)". Give the line numbers as they look when you reach that block.
5. **Rehearse for real** in a clean copy, then check with `diff` (section 5).

## 5. Checking: the diff loop

Rehearse in a throw-away worktree of the previous tag, so mistakes cost nothing:

```
git worktree add --detach /home/websites/rehearsal <previous-tag>
cp -r /home/websites/tutorial_final/.vscode /home/websites/rehearsal/
```

(`.vscode` is not in the commit, so copy it, or the red lines and settings are missing. Open the **top folder** in VS Code.)

After typing, compare every typed file to the committed one:

```
for f in file1 file2; do diff /home/websites/rehearsal/PATH/$f /home/websites/tutorial_final/PATH/$f; done; echo finished
```

Only `finished` means a perfect run. Reading the output: `57a58,62` is "after line 57 of the first file, add lines 58 to 62 of the second". `<` lines are only in your typed file, `>` only in the committed one, `c` is a change. The filename is not printed, so run one file at a time when you need to know which.

Two quick checks while you are mid-way: `git -C <worktree> status --short` shows which files are changed or new, and `git -C <worktree> diff <file>` shows exactly what has been typed so far.

## 6. When it goes wrong

| What you see | Cause | Fix |
| --- | --- | --- |
| The file looks right on screen but `diff` says it is unchanged | not saved | Ctrl+S after every file |
| Text typed in the wrong file or folder | cursor was elsewhere, or the old `auth/` copy of a file | undo or discard that file (`git checkout -- <file>` in the worktree), open the right one, retype the block |
| Half a line, then junk, partway through a block | you clicked another window (the chat, a terminal) while typer was typing | stop touching anything until `done`. Clear the file and retype that block alone (section 7) |
| Blank first line in a new file | the block was `[[code]]`, and typer opens a new line even in an empty file | tag the block `[[new]]` (fixed in the patched typer). Otherwise Ctrl+Home, Delete, Ctrl+S |
| Red-line text added at the **end** of the line, not replacing it | selection was cancelled (a click, a key, or a screenshot between selecting and tapping) | select the whole line including the stray text, tap again |
| `# he` or part of the red prefix left at the start | Home did not take effect | delete the leftovers by hand |
| Extra blank lines between blocks | you pressed Enter before a tap | delete them. Typer opens the line itself |
| First block of a run lands wrong | no opening Enter on the first block | press Enter (and Backspace if the file auto-indents) before that tap |
| A filename or word changed (`auth.js` became `AuthenticatorAssertionResponse.js`) | autocomplete accepted on a `.` | Settings: Accept Suggestion On Commit Character off, On Enter off. Fix the line by hand |
| A stray closing `-->` or `*/` at the end | VS Code added its own closer when `<!--` or `/*` was typed | delete it |
| A closing line is two spaces short (`} catch {`, `</section>`, `),`) | VS Code re-indents a line that starts with a closing bracket or tag | set `"editor.autoIndent": "none"` and `"editor.formatOnType": false` in `.vscode/settings.json`. Checked on `RegisterView.vue`: all four lost indents came out right. Otherwise fix by hand |
| An extra `>` at the end of a replaced tag line (`<RouterLink ...>`) | cause unknown. Seen twice on the same line, so it repeats. Not fixed by `autoSurround: never` (tried) | delete it. The run sheet says where |
| A stray `-->` after a multi-line `<!--` comment | cause unknown (looks like VS Code closing the comment itself, though the bracket setting is off) | delete it, and any empty line above it |
| One letter missing (`emai` for `email`) | typer lost a keystroke (seen once). It types at 20 ms per key | the `diff` finds it. Fix by hand, or raise `--delay` and `--hold` |
| Your typing appears in the chat window and sends messages | focus was in the chat box when you tapped | Ctrl+C in the typer terminal at once. Click into the editor first, then tap |
| A block went into the wrong place | tapped with the cursor on the wrong line | undo, check with `git diff`, restart from that block (section 7) |
| The `#` key gives a backslash after a crash | typer left the layout on `us` | `pkill -INT -f typer.py`, which restores `gb` |
| `Operation not permitted` or nothing types | ydotoold not running | `systemctl --user status ydotoold` |

## 7. Recovery recipes

**Retype one block on its own.** Typer cannot skip blocks, so extract the one you want (here block 16):

```
awk '/^\[\[(code|overwrite|new|replace:[0-9]+)\]\]$/{n++} n==16' script.txt > /tmp/block16.txt
python3 /home/utilities/typer/typer.py --no-block-separator /tmp/block16.txt
```

**Restart part-way (here from block 4 to the end):**

```
awk '/^\[\[(code|overwrite|new|replace:[0-9]+)\]\]$/{n++} n>=4' script.txt > /tmp/from4.txt
python3 /home/utilities/typer/typer.py --no-block-separator /tmp/from4.txt
```

The new run counts from 1, so its counter is always behind the run sheet (here by three). Its first block gets no opening Enter from typer, so press Enter yourself first (and Backspace in a file that auto-indents).

**Repair, then restart:**
1. Undo or delete the damage by hand.
2. `git -C <worktree> diff <file>` must show **only** the blocks you meant to have typed so far. Anything else is damage still to remove.
3. Extract the remaining blocks and restart as above.

**Discard one file and start it again:** `git -C <worktree> checkout -- <path>`. For a new, untracked file, empty it instead (`: > <path>`).

**Stop typer:** Ctrl+C in its own terminal. It restores your keyboard layout.

## 8. Settings that matter (VS Code)

- Editor: Auto Closing Quotes and Auto Closing Brackets: **never**.
- Html: Auto Closing Tags: **off** (the `.vue` files are full of tags).
- `.vscode/settings.json`: `"editor.autoIndent": "none"` and `"editor.formatOnType": false`. (`"editor.autoSurround": "never"` is also in the file as a precaution; it did not fix the extra `>`.)
- For recordings, make the selection red so the lines about to be replaced are unmistakable. `.vscode/settings.json`: `"workbench.colorCustomizations": {"editor.selectionBackground": "#ff4d4d88", "editor.inactiveSelectionBackground": "#ff4d4d55"}`. It turns every selection red, including the ones in the red-line pair recipe. (Proven in the scratch folder `/tmp/rt` only; not yet added to the tutorial's own settings.)
- Files: Insert Final Newline: **on**, and new Python files are typed without the last blank line so the save adds the newline.
- Editor: Accept Suggestion On Commit Character: **off**. Accept Suggestion On Enter: **off**.
- Caps Lock off. Tab Moves Focus off (Ctrl+M toggles it).
- Open the **top folder** (the repository root or the worktree), not `backend` or `frontend`.
- Start typer in a **separate terminal window**, not VS Code's own.

## 9. Open questions and what is settled

- **Settled (13 Dec):** `[[replace:N]]` works (see recipe 4). It relies on VS Code's default Ctrl+L binding (Expand Line Selection).
- **Settled (12 Dec):** the lost indents on closing lines stop when `editor.autoIndent` is `none`. Retyped in a fresh rehearsal: all of script 2 (six new files, 26 `router.js` blocks, `App.vue`, `style.css`) came out exact apart from the two items below. The `[[new]]` tag works: no new file started with a blank line.
- **Still open, both only in `.vue` files and both ignoring the bracket, quote, surround and auto-indent settings:** the extra `>` on the `RouterLink` line (block 36 of script 2, repeated), and the stray `-->` after the multi-line comment in `AccountView.vue` (block 6, repeated). Delete by hand; the run sheet marks the blocks. Next idea if they need fixing for good: look at the Vue and HTML extensions' own settings (tag and comment completion), or disable the Vue extension for a recording.
- **Also seen:** a dropped keystroke (`emai`, once), and an accidental paste (Ctrl+V into the wrong file). The `diff` loop catches both.
