# Release notes

Every published tag requires a curated tracked file named:

```text
release-notes/vX.Y.Z.md
```

The file is the authoritative GitHub Release body. It must state:

- supported or prerelease classification;
- user-visible changes;
- compatibility and migration constraints;
- platform and runtime support;
- verification evidence; and
- known limitations.

Release notes are reviewed before tagging. Generated notes are not accepted as
a substitute for this file.

## v1 package

The notes of a release of the v1 Python package also contain:

- a section `Tested platforms` that lists every tested combination of
  operating system and version, architecture, and Python version, and
  nothing that was not run (`cli@v1` PK-CLI-016, PK-CLI-046);
- a section `Breaking changes` when a contract breaks: per contract the
  old and the new version, the migration steps, and whether a rollback
  is possible (`v0-migration@v1` PK-COMPAT-004), with each change
  classified as compatible, conditionally compatible, or breaking
  (PK-COMPAT-005);
- what is signed and how to verify it, or the plain statement that
  nothing is signed; a checksum is described as integrity only
  (`security@v1` PK-SEC-010).

A file may exist as a draft before its release exists; it then says so
in its title and its status section. `v1.0.0-beta.1.md` is such a
draft. `scripts/maintain.sh`, which read this directory for the ended
alpha line, does not build or publish the v1 package
(`docs/release-build.md`).
