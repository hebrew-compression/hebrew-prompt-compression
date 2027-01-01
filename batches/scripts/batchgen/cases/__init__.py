"""Dataset rules, scheduling, case text helpers, and validation.

Modules (lower modules never import higher ones):
  spec        dataset rules: domains, key order, LENGTH_PATTERN, hard limits
  schedule    case slots (128 IDs + style positions), chunking, run-ID mapping
  text        text helpers: word count, range check, doc title, agent company key
  validation  the prompt's self-check and uniqueness checks in code
"""
