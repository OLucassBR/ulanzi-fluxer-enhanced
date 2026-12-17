# Contributing

Install the [runtime dependencies](docs/installation/README.md), Git, Bash, Node.js, JavaScriptCoreGTK 4.1 with introspection and optionally WebKitGTK 4.1 and GTK 3. Use a normal Linux user. The GUI is in Brazilian Portuguese. Include a short English explanation in pull requests.

1. Create a branch from main. Read the [architecture and release guide](docs/development/README.md).
2. Change the smallest relevant component in plugin/. Keep action UUIDs and saved settings compatible. Add regression tests in tests/. Never exercise a real call in automated tests.
3. Run `python3 -B scripts/demos.py` when visual data changes. Review generated differences, including font-dependent PNGs. Update both READMEs when user-facing behavior changes.
4. Add any new public file to scripts/files.txt in bytewise sorted order. Run `bash scripts/check.sh` and inspect dist/. Build only with `python3 -B scripts/source.py`.
5. Open a pull request describing the problem, tests, environment and compatibility impact. Use synthetic data in examples. Distinguish simulated behavior from physical tests and include third-party notices where needed.
