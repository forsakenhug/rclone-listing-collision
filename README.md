# Rclone Listing Collision

An offline, read-only check for paths that appear as both a file and a directory in a saved `rclone lsjson` array. It can help diagnose missing entries in consumers that use only the path as a deduplication key.

```sh
python audit_listing.py fixtures/mixed.json
python audit_listing.py fixtures/separate.json
python -m unittest -v
```

Pass the existing snapshot filename or `-` to read stdin. The tool never invokes rclone, connects to a remote, writes a snapshot or deletes anything. Keep listing reports private if they contain sensitive names.

The example has two entries named `Weekly photos`: one file and one directory. A path-only key collapses two rows into one; a path + kind key preserves both. Exit 1 means at least one mixed-kind collision; exit 0 means no mixed-kind collision; exit 2 means invalid input. Same-kind repeats are reported separately, not treated as confirmed duplicate objects (even two same-kind rows can represent different IDs). No inference about object identity, backend-specific names, case folding, or Unicode normalization is made. The input must be one JSON array with string `Path` and boolean `IsDir` for every row.

Motivated by [rclone-ui issue #308](https://github.com/rclone/rclone-ui/issues/308). We reproduced its actual [fetch routine](https://github.com/rclone/rclone-ui/blob/efcb6c06af59851bdd9e40d8e4caa538b08e6274/core/browse/listing.go) in an isolated Go harness with synthetic entries and stubbed backend/listing helpers. On Go 1.27.5 (Windows), file-first and directory-first, in one batch or across batches, each retained/emitted 1 instead of 2. The path+kind variant retained/emitted both in all four; same-kind repeated and distinct-parent controls remained unchanged. This is not an upstream patch; no live Google Drive, GUI, or React rendering was tested. The audit is useful on its own to quantify collisions from an already saved snapshot before investigating the listing consumer.

The Python CLI and its 20 tests were verified on CPython 3.14.10/Windows. Built with AI assistance.
