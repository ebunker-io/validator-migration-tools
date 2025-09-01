import json
import argparse
from pathlib import Path


def load_pubkeys_from_txt(file_path: str) -> set[str]:
    """Load public keys from a text file, ignoring empty lines and whitespace."""
    with open(file_path, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def load_pubkeys_from_json(file_path: str) -> set[str]:
    """Load public keys from a JSON file (expects shares[].payload.publicKey)."""
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {
        share.get("payload", {}).get("publicKey")
        for share in data.get("shares", [])
        if share.get("payload", {}).get("publicKey")
    }


def compare_pubkeys(pubkeys_txt: set[str], pubkeys_json: set[str]) -> None:
    """Compare public keys between two sets and print differences."""
    if pubkeys_txt == pubkeys_json:
        print("✅ Public keys match perfectly in both files.")
        return

    print("❌ Public keys differ between the two files.")

    only_in_txt = pubkeys_txt - pubkeys_json
    only_in_json = pubkeys_json - pubkeys_txt

    if only_in_txt:
        print("\nPublic keys only in the TXT file:")
        print("\n".join(sorted(only_in_txt)))

    if only_in_json:
        print("\nPublic keys only in the JSON file:")
        print("\n".join(sorted(only_in_json)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare public keys from a TXT file and a JSON file.")
    parser.add_argument("txt_file", type=Path, help="Path to the TXT file containing public keys.")
    parser.add_argument("json_file", type=Path, help="Path to the JSON file containing key shares.")
    args = parser.parse_args()

    txt_pubkeys = load_pubkeys_from_txt(args.txt_file)
    json_pubkeys = load_pubkeys_from_json(args.json_file)
    compare_pubkeys(txt_pubkeys, json_pubkeys)
