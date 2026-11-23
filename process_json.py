"""CLI: python process_json.py email.json [output_dir]"""
import sys

from processing import process_json_file

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python process_json.py <email.json> [output_dir]")
    result = process_json_file(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"PDF:  {result['pdf']}\nJSON: {result['json']}")
