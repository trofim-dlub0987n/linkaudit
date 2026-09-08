# linkaudit

`linkaudit` walks a directory tree without following symlinks and reports absolute or broken links. It is built for scheduled filesystem checks and exits non-zero when it finds something worth reviewing.

## Quick start

```
python -m linkaudit.cli /srv --json
```

Install editable if you keep it checked out:

```
python -m pip install -e .
linkaudit /srv --json
```

## Options

| Flag | Default | Description |
| --- | --- | --- |
| `ROOT` | required | Directory to scan. |
| `--json` | off | Print one JSON object instead of line-oriented text. |
| `--absolute-only` | off | Hide broken relative links; keep absolute links. |
| `--broken-only` | off | Hide valid absolute links; keep broken links. |
| `--version` | | Print version and exit. |

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | No matching links. |
| 1 | At least one matching link or scan error. |
| 2 | Bad arguments or unreadable root. |

## Sample output

Command:

```
linkaudit /srv --json
```

Output:

```json
{
  "root": "/srv",
  "scanned": 14,
  "findings": [
    {
      "path": "releases/current",
      "target": "/srv/releases/2024-11-02",
      "absolute": true,
      "broken": false
    },
    {
      "path": "shared/config",
      "target": "../missing/config",
      "absolute": false,
      "broken": true
    }
  ],
  "errors": []
}
```

Text mode prints one tab-separated line per finding. Directories are not followed, so symlink loops are ignored during traversal.

## Tests

```
python -m unittest discover -s tests
```
