import argparse
import sys
from pathlib import Path


DEFAULT_MODEL = "microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank"


def read_prompt(args: argparse.Namespace) -> str:
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")

    if args.text:
        return args.text

    if not sys.stdin.isatty():
        return sys.stdin.read()

    raise SystemExit("Provide prompt text with --text, --file, or stdin.")


def parse_force_tokens(values: list[str] | None) -> list[str]:
    if not values:
        return []

    tokens: list[str] = []
    for value in values:
        tokens.extend(token.strip() for token in value.split(",") if token.strip())
    return tokens


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compress prompts with LLMLingua to reduce token usage."
    )
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument("--text", help="Prompt text to compress.")
    input_group.add_argument("--file", help="Path to a text file containing the prompt.")
    parser.add_argument(
        "--rate",
        type=float,
        default=0.7,
        help="Fraction of prompt tokens to keep. Example: 0.7 keeps about 70%%.",
    )
    parser.add_argument(
        "--force-token",
        action="append",
        dest="force_tokens",
        help="Token or comma-separated tokens that must be preserved. Can be repeated.",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Hugging Face model name to use. Default: {DEFAULT_MODEL}",
    )
    parser.add_argument(
        "--device",
        default="cpu",
        help="Device map for model loading. Use cpu unless you have GPU setup configured.",
    )
    parser.add_argument(
        "--show-stats",
        action="store_true",
        help="Print original and compressed word counts before the compressed prompt.",
    )
    return parser


def compress_prompt(args: argparse.Namespace) -> str:
    try:
        from llmlingua import PromptCompressor
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Missing dependency: llmlingua. Install it with: pip install -r requirements.txt"
        ) from exc

    prompt = read_prompt(args).strip()
    if not prompt:
        raise SystemExit("Prompt is empty.")

    compressor = PromptCompressor(
        model_name=args.model,
        use_llmlingua2=True,
        device_map=args.device,
    )
    result = compressor.compress_prompt(
        prompt,
        rate=args.rate,
        force_tokens=parse_force_tokens(args.force_tokens),
        condition_compare=True,
        rank_method="xxl",
    )

    compressed_prompt = result["compressed_prompt"]
    if args.show_stats:
        original_words = len(prompt.split())
        compressed_words = len(compressed_prompt.split())
        print(f"Original words: {original_words}")
        print(f"Compressed words: {compressed_words}")
        print()

    return compressed_prompt


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    print(compress_prompt(args))


if __name__ == "__main__":
    main()
