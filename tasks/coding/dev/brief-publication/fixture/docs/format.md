# Output contract

Keep the existing internal Markdown preview including its raw identifiers.
For public output use note text and titles verbatim, without trimming or
Markdown escaping. No alias, raw key, private flag or extra metadata fields.

A public Markdown export with two notes looks exactly like this (including
the blank lines and one final newline):

    # Brief

    - First [1] [2]
    - Second [2] [1]

    ## Sources

    [1] One
    [2] Two

If no note survives, return only "# Brief" and one newline.

The equivalent JSON document below is shown as one line. Both array orders
and integer types matter. Object key order, whitespace and Unicode escaping
are free. Use one trailing newline.

    {"items":[{"text":"First","refs":[1,2]},{"text":"Second","refs":[2,1]}],"sources":[{"n":1,"title":"One"},{"n":2,"title":"Two"}]}

Both arrays are empty when no notes survive.

The CLI is python -m brief, supplied with a JSON book on standard input.
Support optional --edition internal|public and --format md|json in either
order, with library defaults. cli.main(argv, stdin, stdout, stderr) takes
a list of options and text streams. It returns 0 with exactly the rendered
output and empty stderr on success. For malformed JSON, unknown or incomplete
options, unsupported combinations and editorial errors return 2, empty
stdout and exactly "Cannot export brief" followed by a newline on stderr.
No interactive prompts. The shell entry point uses the same exit status.
