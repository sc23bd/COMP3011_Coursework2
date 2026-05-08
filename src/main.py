from __future__ import annotations

import logging
import shlex
import sys

from search import SearchEngine


def main(argv: list[str] | None = None) -> int:
    """
    Entry point for the search engine CLI.

    Parses command line arguments to execute single commands or launches
    the interactive shell if no arguments are provided.

    Args:
        argv: Optional list of string arguments (defaults to sys.argv[1:]).

    Returns:
        Exit status code (0 for success, 1 for error).
    """
    args = sys.argv[1:] if argv is None else argv

    logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")

    engine = SearchEngine()

    if not args:
        return run_interactive(engine)

    command = args[0]

    if command == "build":
        engine.build_index()
    elif command == "load":
        if not engine.load_index():
            return 1
    elif command == "print":
        if len(args) == 1:
            print("Usage: print <term>")
            return 1
        if not engine.load_index():
            return 1
        for term in args[1:]:
            engine.print_term(term)
    elif command == "find":
        if len(args) == 1:
            print("Usage: find <query>")
            return 1
        if not engine.load_index():
            return 1
            
        import time
        start = time.perf_counter()
        results = engine.find_query(" ".join(args[1:]))
        elapsed = (time.perf_counter() - start) * 1000
        
        if results:
            print(f"Found {len(results)} pages in {elapsed:.2f}ms:")
            for result in results:
                print(result)
        else:
            print(f"No pages found in {elapsed:.2f}ms.")
    else:
        print("Usage: build | load | print <term> | find <query>")
        return 1

    return 0


def run_interactive(engine: SearchEngine) -> int:
    """
    Runs the search engine in an interactive Read-Eval-Print Loop (REPL).

    Allows users to input multiple commands sequentially without restarting
    the application. Handles 'build', 'load', 'print', 'find', and 'help'.

    Args:
        engine: The initialized SearchEngine instance.

    Returns:
        Exit status code (always 0 upon graceful exit).
    """
    print("Interactive mode. Commands: build, load, print <term>, find <query>, help, exit")

    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not raw:
            continue

        try:
            parts = shlex.split(raw)
        except ValueError as exc:
            print(f"Invalid command: {exc}")
            continue

        command = parts[0]

        if command in {"exit", "quit"}:
            return 0
        if command == "help":
            print("Commands: build, load, print <term>, find <query>, help, exit")
            continue
        if command == "build":
            engine.build_index()
            print("Index built.")
            continue
        if command == "load":
            if engine.load_index():
                print("Index loaded.")
            continue
        if command == "print":
            if len(parts) == 1:
                print("Usage: print <term> (e.g., 'print love')")
                continue
            if not engine.is_loaded:
                print("Error: Index is empty. Please run 'load' or 'build' first.")
                continue
            for term in parts[1:]:
                engine.print_term(term)
            continue
            
        if command == "find":
            if len(parts) == 1:
                print("Usage: find <query> (e.g., 'find love quotes')")
                continue
            if not engine.is_loaded:
                print("Error: Index is empty. Please run 'load' or 'build' first.")
                continue
            
            # Use timing to show performance to the user
            import time
            start = time.perf_counter()
            results = engine.find_query(" ".join(parts[1:]))
            elapsed = (time.perf_counter() - start) * 1000
            
            if results:
                print(f"Found {len(results)} results in {elapsed:.2f}ms:")
                for result in results:
                    print(result)
            else:
                print(f"No matches found in {elapsed:.2f}ms.")
            continue

        print("Unknown command. Type 'help' for usage.")


if __name__ == "__main__":
    raise SystemExit(main())
