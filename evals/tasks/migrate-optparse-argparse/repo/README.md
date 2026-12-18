# wordstat

Counts the most common words in text files.

    python wordstat.py [options] FILE [FILE ...]

Use `-` as a file name to read standard input. Words from all files are counted together.

## Options

| Option | Meaning |
| --- | --- |
| `-n N`, `--top N` | Show the N most common words, 0 for all. Default 10. |
| `-m N`, `--min-length N` | Ignore words shorter than N letters. Default 1. |
| `-i`, `--ignore-case` | Count `Word` and `word` as the same word. |
| `-f FORMAT`, `--format FORMAT` | `text` (default) or `json`. |
| `-x FILE`, `--exclude-file FILE` | Skip the words listed in FILE, one per line (case-insensitive). |
| `--version` | Print the version, for example `wordstat 1.4.0`. |
| `-h`, `--help` | Show help. |

Options can go before, between or after the file names. Short flags can be combined (`-in5` is `-i -n 5`), and long options can be shortened while they stay unambiguous (`--ign`, `--form json`).

## Examples

    python wordstat.py notes.txt
    python wordstat.py -i chapter1.txt --top 20 chapter2.txt
    python wordstat.py --format json -x stopwords.txt notes.txt
    cat notes.txt | python wordstat.py -

## Exit codes

- 0: success
- 1: an input file or the exclude file could not be read (`wordstat: error: cannot read FILE`)
- 2: bad usage: unknown option, bad option value or no input files

## Tests

    python -m unittest discover -s tests -t .
