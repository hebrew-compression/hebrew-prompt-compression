"""Building blocks of generate_batch.py: dataset spec, schedule, case checks, prompts, LLM client, run loop.

Origin: new package index (replaces the section structure of original generate_batch.py, lines 63-855).
Changes: new file documenting the module layout; no runtime logic.

Module map (lower modules never import higher ones):
  spec            dataset rules: domains, length table, limits (keep in sync with the prompt file)
  schedule        which case IDs exist, their pattern position, run-number IDs
  case_text       reading pieces of a case: word count, doc title, company name
  validation      the prompt's self-check, done in code
  llm_client      chat messages, Reply, the OpenAI-compatible client
  prompt_builder  system prompt and per-chunk request text
  reply_parser    model reply text -> list of case dicts
  token_budget    request + answer must fit the server's context window
  storage         JSON files: atomic writes, resume reads, --existing datasets
  progress        tqdm bar or log lines with an ETA
  generator       the run loop: request, check, retry, save
"""
