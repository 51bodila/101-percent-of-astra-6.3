#!/usr/bin/env python3
"""wordstat: count the most common words in text files."""
import argparse
import sys

from formatting import format_json, format_text
from textstats import count_words, top_words

VERSION = "1.4.0"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="wordstat",
        usage="%(prog)s [options] FILE [FILE ...]",
        description="Count the most common words in text files. "
        "Use - as a file name to read standard input.",
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    parser.add_argument("-n", "--top", type=int, default=10, metavar="N",
                        help="show the N most common words, 0 for all (default: %(default)s)")
    parser.add_argument("-m", "--min-length", type=int, default=1, metavar="N",
                        help="ignore words shorter than N letters (default: %(default)s)")
    parser.add_argument("-i", "--ignore-case", action="store_true", default=False,
                        help="count Word and word as the same word")
    parser.add_argument("-f", "--format", choices=["text", "json"], default="text",
                        metavar="FORMAT", help="output format: text or json (default: %(default)s)")
    parser.add_argument("-x", "--exclude-file", metavar="FILE",
                        help="skip the words listed in FILE, one per line")
    parser.add_argument("files", nargs="*", metavar="FILE", help="text files, - for standard input")
    return parser


def read_input(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def read_exclusions(path):
    with open(path, encoding="utf-8") as handle:
        return [line.strip() for line in handle if line.strip()]


def main(argv=None):
    parser = build_parser()
    # Intermixed parsing keeps optparse's behavior: options may sit between file names.
    options = parser.parse_intermixed_args(argv)
    files = options.files
    if not files:
        parser.error("no input files (use - for standard input)")

    exclude = []
    if options.exclude_file:
        try:
            exclude = read_exclusions(options.exclude_file)
        except OSError:
            sys.stderr.write("wordstat: error: cannot read %s\n" % options.exclude_file)
            return 1

    texts = []
    for path in files:
        try:
            texts.append(read_input(path))
        except OSError:
            sys.stderr.write("wordstat: error: cannot read %s\n" % path)
            return 1

    counts = count_words(texts, ignore_case=options.ignore_case,
                         min_length=options.min_length, exclude=exclude)
    rows = top_words(counts, options.top)
    total = sum(counts.values())
    if options.format == "json":
        print(format_json(rows, total, len(counts)))
    else:
        print(format_text(rows, total, len(counts)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
