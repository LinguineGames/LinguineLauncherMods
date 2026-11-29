"""The repository's check: what contributors, agents and CI all run.

    py -3.12 -I tools/check                                 every mod and every file
    py -3.12 -I tools/check mods/switch/smo-xbox-prompts    one mod's folder (or several)
    py -3.12 -I tools/check --base main                     also the rules that compare with main: revision raised,
                                                            a mod id never reused
    py -3.12 -I tools/check --list mods-list.json.gz        the whole repository, then, only if nothing fails, the
                                                            list of mods (what the publishing workflow runs)

Writes each finding as "FAIL <file>[:<line>]: ..." or "WARN ...", and exits 1 on any failure, 0 otherwise. Warnings
never fail. The rules are spec/README.md's, "Checking, before a merge"; the README
says them in short. The format's own check (spec/known.json) needs its tool's Python packages (numpy, scipy, Pillow
for ryulinguine.texture-recipe): installed in the tool's .pylib, or in the Python that runs this.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import checker  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tools/check", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mods", nargs="*", help="mod folders to check (mods/<system id>/<mod id>); none: everything")
    parser.add_argument("--base", help="the git ref of main to compare with (revision, never-reused ids)")
    parser.add_argument("--list", help="write the list of mods here (gzip) when nothing fails; the whole repository")
    parser.add_argument("--commit", help="the commit the list is made from (default: HEAD)")
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(HERE)), help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = os.path.abspath(args.root)

    if args.list and args.mods:
        parser.error("--list checks the whole repository: name no mods")
    only = None
    if args.mods:
        only = []
        for m in args.mods:
            path = os.path.abspath(m)
            only.append(checker.rel(root, path) if path.startswith(root) else m.replace("\\", "/").rstrip("/"))

    report = checker.Report()
    base = checker.Base(root, args.base) if args.base else None
    checker.check_tree(root, report, base=base, only=only)

    packed = None
    if only is None and not report.failures:
        commit = args.commit
        if not commit:
            commit = checker.git(root, "rev-parse", "HEAD").stdout.decode().strip() if checker.is_git(root) else "0" * 40
        raw, packed = checker.encode_list(checker.make_list(root, report, commit))
        checker.check_list_limits(report, raw, packed)

    for finding in sorted(report.findings, key=lambda f: (f.level != "fail", f.file, f.line or 0)):
        print(finding)
    count = len(report.mods)
    print(f"{len(report.failures)} failure{'s' if len(report.failures) != 1 else ''}, "
          f"{len(report.warnings)} warning{'s' if len(report.warnings) != 1 else ''}, {count} mod{'s' if count != 1 else ''}")

    if report.failures:
        if args.list:
            print("Nothing published: the list is written only when nothing fails.")
        return 1
    if args.list:
        with open(args.list, "wb") as f:
            f.write(packed)
        print(f"Wrote {args.list} ({len(packed)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
