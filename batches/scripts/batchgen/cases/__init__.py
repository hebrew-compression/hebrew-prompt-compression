"""Dataset rules, scheduling, topics, case normalization, text helpers, and validation.

Modules (lower modules never import higher ones):
  spec        dataset rules: domains, key order, LENGTH_PATTERN, hard limits
  topics      per-domain scopes, sub-areas, goals, and deterministic slot assignment
  schedule    case slots (IDs + style positions), chunking, run-ID mapping
  text        text helpers: word count, range check, doc title, agent company key
  normalize   safe pre-validation fixes (Hebrew abbreviation quotes, history line breaks)
  validation  the prompt's self-check and uniqueness checks in code
"""
