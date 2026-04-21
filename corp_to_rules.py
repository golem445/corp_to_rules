#!/usr/bin/env python3
"""
Generates Hashcat insertion rules for a single base word or every word in a wordlist.
Each rule inserts the word character-by-character at every possible starting position.

Usage:
  python gen_insert_rules.py -b <word>          [-o output.rule] [--max-pos N]
  python gen_insert_rules.py -w <wordlist.txt>  [-o output.rule] [--max-pos N]
"""

import sys
import os
import argparse


def is_hashcat_safe(char: str) -> bool:
    """
    Check if a character is safe to use in a hashcat rule.
    Hashcat rules use spaces as delimiters, so spaces need special handling.
    Unprintable/non-ASCII chars are also skipped.
    """
    return char.isprintable() and char != ' ' and ord(char) < 128


def generate_insertion_rules(word: str, max_position: int = 32) -> list[str]:
    """
    Generate hashcat rules that insert `word` at each possible starting position.

    For a word of length L inserted at start position P:
        i(P+0)char[0]  i(P+1)char[1]  ...  i(P+L-1)char[L-1]

    Args:
        word:         The word/string to insert.
        max_position: Maximum starting position to generate rules for.
                      Hashcat supports positions 0-9 and A-Z (0-35).

    Returns:
        List of hashcat rule strings, one per starting position.
    """
    if not all(is_hashcat_safe(c) for c in word):
        return []

    def encode_pos(n: int) -> str | None:
        if 0 <= n <= 9:
            return str(n)
        elif 10 <= n <= 35:
            return chr(ord('A') + (n - 10))
        return None

    rules = []

    for start_pos in range(max_position + 1):
        rule_parts = []
        valid = True

        for i, char in enumerate(word):
            pos = start_pos + i
            encoded = encode_pos(pos)
            if encoded is None:
                valid = False
                break
            rule_parts.append(f"i{encoded}{char}")

        if valid and rule_parts:
            rules.append(" ".join(rule_parts))

    return rules


def get_words(args: argparse.Namespace) -> list[str]:
    """
    Return a list of words from either the -b base word or -w wordlist file.
    """
    if args.base_word:
        return [args.base_word]

    if not os.path.isfile(args.wordlist):
        print(f"[!] Error: File not found: {args.wordlist}", file=sys.stderr)
        sys.exit(1)

    words = []
    with open(args.wordlist, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            word = line.rstrip('\n').rstrip('\r')
            if word:
                words.append(word)
    return words


def process_words(words: list[str], output_path: str | None, max_position: int):
    """Iterate words, generate insertion rules, and write to output."""
    out = open(output_path, 'w') if output_path else sys.stdout
    total_rules = 0
    skipped_words = 0

    try:
        for word in words:
            rules = generate_insertion_rules(word, max_position)

            if not rules:
                skipped_words += 1
                print(
                    f"[!] Skipping '{word}' "
                    f"(contains unsafe/non-ASCII chars or exceeds position range)",
                    file=sys.stderr
                )
                continue

            out.write(f"# Word: {word}\n")
            for rule in rules:
                out.write(rule + '\n')
                total_rules += 1

    finally:
        if output_path:
            out.close()

    print(
        f"[+] Done. Generated {total_rules} rules from {len(words) - skipped_words} word(s). "
        f"Skipped {skipped_words} word(s).",
        file=sys.stderr
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="gen_insert_rules.py",
        description="Generate hashcat insertion rules for a base word or every word in a wordlist.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        )

    # -b and -w are mutually exclusive, one is required
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "-b", "--base-word",
        metavar="WORD",
        help="Single base word to generate insertion rules for"
    )
    source.add_argument(
        "-w", "--wordlist",
        metavar="FILE",
        help="Wordlist file to generate insertion rules for (one word per line)"
    )

    parser.add_argument(
        "-o", "--output",
        default=None,
        metavar="FILE",
        help="Output rule file (default: stdout)"
    )
    parser.add_argument(
        "--max-pos",
        type=int,
        default=10,
        metavar="N",
        help="Max insertion start position, 0-35 (default: 10)"
    )

    return parser.parse_args()


def main():
    args = parse_args()

    max_position = max(0, min(35, args.max_pos))

    source_label = f"word: '{args.base_word}'" if args.base_word else f"wordlist: {args.wordlist}"
    print(f"[*] Source:       {source_label}", file=sys.stderr)
    print(f"[*] Output:       {args.output or 'stdout'}", file=sys.stderr)
    print(f"[*] Max position: {max_position}", file=sys.stderr)

    words = get_words(args)
    process_words(words, args.output, max_position)


if __name__ == '__main__':
    main()