# Contributing

Thank you for improving Museum Collection Platform.

1. Keep the runtime dependency-free: Python standard library only.
2. Add or update tests for every behaviour change.
3. Run `PYTHONPATH=src python3 -m unittest discover -s tests -v` before
   opening a pull request.
4. Keep money in integer cents and dates as ISO `YYYY-MM-DD` strings at
   the boundary, matching the existing design notes.
5. Describe the workflow you changed (catalogue, exhibitions, loans,
   conservation, provenance, ticketing, reporting or storage) in the
   pull-request summary.
