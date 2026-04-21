from __future__ import annotations

import sys

from src.search import SearchEngine


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    engine = SearchEngine()

    if not args:
        print("Usage: build | load | print <term> | find <query>")
        return 1

    command = args[0]

    if command == "build":
        engine.build_index()
    elif command == "load":
        engine.load_index()
    elif command == "print" and len(args) > 1:
        engine.load_index()
        engine.print_term(" ".join(args[1:]))
    elif command == "find" and len(args) > 1:
        engine.load_index()
        results = engine.find_query(" ".join(args[1:]))
        for result in results:
            print(result)
    else:
        print("Usage: build | load | print <term> | find <query>")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
