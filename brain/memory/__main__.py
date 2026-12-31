"""Manage memory from the terminal: python -m brain.memory add|list|remove"""

import argparse

from brain.memory import ingest, store


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m brain.memory")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("add").add_argument("source", help="file, folder or URL")
    commands.add_parser("list")
    commands.add_parser("remove").add_argument("source", help="as shown by list")
    args = parser.parse_args()

    if args.command == "add":
        try:
            print(ingest.add(args.source))
        except Exception as error:
            print(f"Could not add it: {error}")
    elif args.command == "list":
        for item in store.list_sources():
            print(f"{item['source']} ({item['passages']} passages)")
    else:
        print(f"Removed {store.remove(args.source)} passages")


if __name__ == "__main__":
    main()
