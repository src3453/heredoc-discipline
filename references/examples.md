# Heredoc examples

## Recommended: literal content

```bash
cat <<'CONFIG_YAML'
name: demo
path: $HOME
CONFIG_YAML
```

The quoted delimiter prevents parameter, command, and arithmetic expansion in the body.

## Intentional expansion

```bash
cat <<REPORT_TEXT
Home directory: $HOME
Generated at: $(date -Is)
REPORT_TEXT
```

Use this only when expansion is required. Review every expansion opportunity in the body.

## Nested shell block: delimiter remains at column 1

```bash
if test -f config.yml; then
    cat <<'STATUS_MESSAGE'
Configuration exists.
STATUS_MESSAGE
fi
```

The shell control structure is indented; the closing delimiter is not.

## Multiple heredocs

```bash
diff -u <(cat <<'EXPECTED_TEXT'
alpha
EXPECTED_TEXT
) <(cat <<'ACTUAL_TEXT'
alpha
ACTUAL_TEXT
)
```

Keep declaration and body order intact. Distinct delimiter names make review easier.

## `<<-`: tabs only

The `<<-` operator strips leading TAB characters from body lines and the closing delimiter. It does not strip spaces. Use literal TABs only when this behavior is explicitly wanted. Prefer a column-1 delimiter otherwise.

## Common failure: indented terminator

```bash
cat <<'PAYLOAD'
hello
    PAYLOAD
```

The terminator above is not valid for ordinary `<<`; the leading spaces become part of the line and the shell reaches end-of-file without finding `PAYLOAD`.

## Common failure: delimiter mismatch

```bash
cat <<'PAYLOAD'
hello
payload
```

Delimiter matching is case-sensitive.

## Debugging invisible characters

```sh
sed -n l script.sh
od -An -tx1c script.sh
```

Inspect the exact file bytes, not only a rendered editor view.
