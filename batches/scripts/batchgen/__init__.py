"""Building blocks of generate_batch.py: dataset rules, LLM I/O, and the run loop.

Origin: new package index (replaces the section structure of original generate_batch.py, lines 63-855).
Changes: organized into three layered sub-packages (cases <- llm <- runner); no runtime logic.

Package map (lower layers never import higher ones):
  cases/                dataset rules, scheduling, text helpers, and validation
    spec                domains, key order, LENGTH_PATTERN, hard limits (keep in sync with prompt)
    schedule            which case IDs exist, their pattern position, chunking, run-number IDs
    text                reading pieces of a case: word count, doc title, agent company name
    validation          the prompt's self-check and uniqueness checks, done in code
  llm/                  model communication: client, prompts, reply parsing, token budget
    client              chat messages, Reply, ChatClient protocol, OpenAI-compatible client
    token_budget        request + answer must fit the server's context window (/tokenize)
    prompt_builder      system prompt + harness note and per-chunk request text
    reply_parser        model reply text -> list of case dicts
  runner/               run execution: persistence, progress reporting, and the main loop
    storage             JSON files: atomic writes, resume reads, --existing datasets
    progress            tqdm bar or log lines with an ETA
    generator           the run loop: request, check, retry, save
"""
