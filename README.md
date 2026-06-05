# evalrun-cli

Run prompt eval cases against a canned local stub and score exact-match results. Cases live in a small INI-style file; each run is written to SQLite so pass rates can be compared after a prompt edit.

```
python -m evalrun.cli cases.ini --scorer exact
```

A case file is one section per prompt:

```
[greeting]
prompt = say hello
response = hello
expected = hello
```

Tests run with `python -m unittest discover -s tests`.
