"""Generate Hebrew customer-service cases (batch.json) with a local vLLM server
(or any other OpenAI-compatible API, e.g. DeepSeek, by changing --base-url and --model).

The generation prompt lives in its own Markdown file
(default: batches/prompts/batch_prompt_v4.md), and per-domain scopes, sub-areas,
and goals live in batches/prompts/topics.json, so you can edit both without
touching this code.

How it works:
  1. The case IDs (8 domains x --per-domain, default 16) are split into chunks
     (use --chunk-size 1 for Gemma 4 31B so docs hit full length).
  2. Each chunk is one stateless call to the server through the `openai` library:
       system = the prompt file (legacy v2/v3 files still get HARNESS_NOTE appended)
       human  = active domain scope + IDs/scenarios to write + one-line summaries
                of earlier cases in the same domain so the model avoids repeats.
                --existing datasets are enforced in code without stuffing the prompt.
  3. Before each call the request is measured with vLLM's /tokenize endpoint.
     If it no longer leaves room for the answer, the run stops with a clear message
     (it never sends a request that cannot fit). Servers without /tokenize (hosted
     APIs) skip this check.
  4. The reply is parsed, safe formatting slips (Hebrew abbreviation quotes,
     collapsed history lines) are normalized, and every case is checked against the
     prompt's self-check plus uniqueness against this run and --existing.
     Valid cases are kept; only the failed IDs are requested again, with the list of
     errors, up to --max-attempts times. The reasons are also written to the log.
  5. batch.json is rewritten after every call, so a stopped run resumes where it ended.

IDs: the model writes the prompt's IDs (ins_01 ...). On save they get the run
number: --run 1 -> ins_1_01. On resume they are mapped back.

Output, one folder per run:
  <out-dir>/<model-slug>_run<N>/batch.json    the dataset (JSON array, UTF-8, indent 2)
  <out-dir>/<model-slug>_run<N>/report.json   settings, failed IDs, per-case warnings
  <out-dir>/<model-slug>_run<N>/raw/          every raw model reply (not for git)

Requirements: pip install openai

Usage (vLLM server already running on localhost:8000):
  python generate_batch.py --run 1 --existing batches/feasibility/cases_he.json --dry-run
  python generate_batch.py --run 1 --existing batches/feasibility/cases_he.json --limit 5
  python generate_batch.py --run 1 --existing batches/feasibility/cases_he.json --ids travel_01 it_06
  python generate_batch.py --run 1 --existing batches/feasibility/cases_he.json
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
import urllib.error
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from batchgen.cases.schedule import build_schedule, chunked
from batchgen.cases.text import word_count
from batchgen.cases.topics import DEFAULT_TOPICS_FILE, load_topics
from batchgen.llm.client import build_llm
from batchgen.llm.prompt_builder import build_request, load_system_prompt, make_messages
from batchgen.llm.token_budget import Budget, TokenCounter, vllm_token_counter
from batchgen.runner.generator import RunConfig, generate_dataset
from batchgen.runner.storage import load_existing

log = logging.getLogger("generate_batch")


def slugify(name: str) -> str:
    """Make a string safe for a folder name."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the command-line options."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", type=int, required=True, help="run number, saved in the IDs: --run 1 -> ins_1_01")
    p.add_argument("--model", default="google/gemma-4-31B-it", help="model name as served by vLLM")
    p.add_argument("--base-url", default="http://127.0.0.1:8000/v1", help="OpenAI-compatible endpoint (default: local vLLM)")
    p.add_argument("--api-key-env", default=None,
                   help="NAME of the environment variable holding the API key (hosted APIs only; local vLLM needs none)")
    p.add_argument("--prompt-file", type=Path, default=Path("batches/prompts/batch_prompt_v4.md"))
    p.add_argument("--topics-file", type=Path, default=DEFAULT_TOPICS_FILE,
                   help="per-domain scopes, sub-areas, and goals JSON (use --no-topics to disable)")
    p.add_argument("--no-topics", action="store_true", help="do not inject domain scopes or topics")
    p.add_argument("--per-domain", type=int, default=None,
                   help="cases per domain for this run (e.g. 8 for 64 cases; default uses 16)")
    p.add_argument("--existing", type=Path, nargs="*", default=[],
                   help="earlier datasets whose people/companies/plans must not be reused (checked in code)")
    p.add_argument("--out-dir", type=Path, default=Path("batches/generated"))
    p.add_argument("--chunk-size", type=int, default=5, help="cases per call (5 fits max-model-len 12288)")
    p.add_argument("--doc-boost", type=float, default=1.3,
                   help="ask for this many times the length table's doc words (the model tends to write short)")
    p.add_argument("--limit", type=int, default=None, help="only the first N cases (pilot run)")
    p.add_argument("--ids", nargs="+", default=[], help="only these prompt IDs, e.g. --ids travel_01 it_06 shop_06")
    p.add_argument("--max-attempts", type=int, default=3, help="calls per chunk before giving up on its failed IDs")
    p.add_argument("--strict-lengths", action="store_true", help="treat the ~ length pattern as hard errors")
    p.add_argument("--length-tolerance", type=float, default=0.10, help="slack on the ~ length pattern (0.10 = 10%%)")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--max-model-len", type=int, default=12288,
                   help="the server's --max-model-len (read from the server when it reports it)")
    p.add_argument("--max-tokens", type=int, default=8000, help="upper limit for one answer")
    p.add_argument("--min-tokens-per-case", type=int, default=1000,
                   help="stop before a call if the answer room is below this x cases")
    p.add_argument("--timeout", type=float, default=1800, help="seconds to wait for one answer")
    p.add_argument("--no-json-mode", dest="json_mode", action="store_false",
                   help="do not ask the server for JSON-only output")
    p.add_argument("--thinking", action="store_true",
                   help="let Gemma think before answering (slower; use --chunk-size 1 and a server "
                        "started with --reasoning-parser gemma4)")
    p.add_argument("--dry-run", action="store_true", help="print the first request and its token count, no generation")
    return p.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point: load inputs, check the server, then dry-run or generate."""
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Hebrew output on Windows consoles

    system_prompt = load_system_prompt(args.prompt_file)
    topics = None if args.no_topics else load_topics(args.topics_file)
    existing = load_existing(args.existing)
    budget = Budget(args.max_model_len, args.max_tokens, args.min_tokens_per_case)

    count_tokens: TokenCounter | None = None
    server_max: int | None = None
    try:
        count_tokens, server_max = vllm_token_counter(args.base_url, args.model)
    except urllib.error.HTTPError as err:
        if err.code != 404:
            log.error("The server at %s answered /tokenize with HTTP %d", args.base_url, err.code)
            return 2
        log.warning("No /tokenize on %s: the context-size check is off (fine for hosted APIs)", args.base_url)
    except (urllib.error.URLError, OSError, KeyError, ValueError) as err:
        if args.dry_run:
            log.warning("Cannot reach %s (%s); skipping /tokenize in --dry-run", args.base_url, err)
        else:
            log.error("Cannot reach the server at %s (%s). For local vLLM: `vllm-status`", args.base_url, err)
            return 2
    if server_max and server_max != budget.max_model_len:
        log.info("Server reports max_model_len %d; using it instead of %d", server_max, budget.max_model_len)
        budget.max_model_len = server_max

    run_name = f"{slugify(args.model)}_run{args.run}"
    cfg = RunConfig(
        run=args.run,
        chunk_size=args.chunk_size,
        per_domain=args.per_domain,
        max_attempts=args.max_attempts,
        strict_lengths=args.strict_lengths,
        length_tolerance=args.length_tolerance,
        limit=args.limit,
        ids=args.ids,
        doc_boost=args.doc_boost,
        budget=budget,
        meta={
            "model": args.model,
            "run": args.run,
            "prompt_file": str(args.prompt_file),
            "topics_file": None if args.no_topics else str(args.topics_file),
            "per_domain": args.per_domain,
            "existing": [str(p) for p in args.existing],
            "chunk_size": args.chunk_size,
            "doc_boost": args.doc_boost,
            "thinking": args.thinking,
            "ids": args.ids,
            "limit": args.limit,
            "temperature": args.temperature,
            "seed": args.seed,
            "max_model_len": budget.max_model_len,
            "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
    )

    if args.dry_run:
        full = build_schedule(per_domain=cfg.per_domain, topics=topics, run=cfg.run)
        selected = [s for s in full if not args.ids or s.id in set(args.ids)]
        first_chunk = next(chunked(selected, cfg.chunk_size))
        request = build_request(first_chunk, earlier=[], feedback=[], doc_boost=cfg.doc_boost)
        print(f"System prompt: {word_count(system_prompt)} words from {args.prompt_file}")
        print(f"Existing cases (checked in code only): {len(existing)} from {[str(p) for p in args.existing]}")
        if count_tokens is not None:
            tokens = count_tokens(make_messages(system_prompt, request))
            print(f"First request: {tokens} tokens; answer room {budget.max_model_len - tokens} "
                  f"of max_model_len {budget.max_model_len}")
        print(f"Output folder: {args.out_dir / run_name}\n")
        print(request)
        return 0

    out_dir = args.out_dir / run_name
    log.info("=== %s -> %s", args.model, out_dir)
    summary = generate_dataset(build_llm(args), system_prompt, out_dir, cfg,
                               existing=existing, topics=topics, count_tokens=count_tokens)
    log.info("=== %d/%d cases, failed: %s", summary.accepted, summary.total, summary.failed_ids or "none")
    if summary.stopped:
        log.error("=== stopped early: %s", summary.stopped)
        return 3
    return 1 if summary.failed_ids else 0


if __name__ == "__main__":
    sys.exit(main())
