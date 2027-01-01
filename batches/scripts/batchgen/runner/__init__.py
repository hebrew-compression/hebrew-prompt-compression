"""Run execution: JSON persistence, progress display, and the generation loop.

Modules:
  storage    atomic JSON writes, resume reads, loading --existing datasets
  progress   tqdm progress bar or log-line ETA
  generator  RunConfig, RunSummary, and the generate_dataset run loop
"""
