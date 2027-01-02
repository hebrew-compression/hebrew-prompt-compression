"""Model I/O: OpenAI-compatible client, prompt building, reply parsing, and token budget.

Modules:
  client          Message/Reply types, ChatClient protocol, OpenAIChat, build_llm
  token_budget    context-window Budget and vLLM /tokenize counter
  prompt_builder  system prompt loading and compact per-chunk request building
  reply_parser    extracts case dicts from raw model replies
"""
