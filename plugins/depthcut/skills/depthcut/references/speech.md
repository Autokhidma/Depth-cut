# Words: Darija, French, English, and captions in two languages

## 1. Transcribe
`python S/transcribe.py clip.mp4 words.json` listens first and picks the engine itself.
- **Darija with French and English inside** (`--lang darija`): finds where the language changes, even inside one sentence, writes Arabic parts in Arabic letters and French or English parts in Latin letters, and gives every word its own time. First use downloads 1.9 GB and needs about 4 GB of free memory. On a small computer: `--engine light` (280 MB, more spelling mistakes, same times).
- **English, French, Spanish and other European languages**: fast engine, 490 MB.
- Everything else: `--lang tr` and so on, through whisper.

Darija has no fixed spelling and no engine writes it perfectly. **Always do step 2.** Expect to correct names, brands, numbers and some short French words that get swallowed ("un", "sans", "de").

## 2. Word check, every time
1. `python S/words.py sheet words.json` prints one numbered sentence per line and saves `words.lines.txt`.
2. Read it as somebody who knows the subject. Correct what is clearly wrong: names from the user's message, brand, city, product, numbers as they should look on screen (20, 5000 DA). Write Darija the way the user writes it in chat. Do not "improve" it into standard Arabic and do not translate French words he says in French.
3. Show the user the lines you are not sure about, and only those. Never guess a price or a name.
4. `python S/words.py apply words.json words.lines.txt`. Every word keeps its time.

Words that come back in every video go into `words.txt` in the project folder, one per line: `heard = right`. It is applied by itself.

## 3. Two languages on screen
1. `python S/words.py sheet cut.words.json --to fr` after the cut (times must be the final ones).
2. Replace each line by the translation. Short and spoken, like a subtitle: about 40 characters, same meaning, no word-for-word. Keep the line numbers.
3. `python S/words.py second cut.words.fr.txt cut.words.json`, then `scaffold.py ... --second second.json`, or by hand `"second":"second.json"` at the top of edit.json. Scenes with big key words get `{"type":"captions","only":"second","y":0.80}`: only the translation, below the design.

The spoken language stays big, the second one is smaller and quiet below it. Captions options: `second`:false hides it in one scene, `secondColor`, `secondSize`. Leave the lowest 16% free, so put captions at `y` 0.70-0.74. With two languages use `per` 3-4 and fewer key words; the screen is already busy.

Which pair: Darija + French for Algeria, French + English for abroad, English + Arabic for the Gulf. The big line is always what is spoken.

## 4. Mixed lines
Arabic reads right to left while French inside it stays left to right; the engine does this by itself, in captions and in every text layer. Key words can be in either script. Do not put both scripts in one key word.

## 5. Subtitle files
`python S/words.py srt cut.words.json --second second.json` (or `--vtt`) for YouTube, Facebook or a client who wants to change text later.
