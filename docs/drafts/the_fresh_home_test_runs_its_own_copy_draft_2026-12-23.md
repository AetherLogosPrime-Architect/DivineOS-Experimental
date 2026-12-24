# The fresh-home test runs this checkout (draft, 2026-12-23)

Written after the build; it is not a design made beforehand.

## The idea

A test that starts a child Python must test the code in this checkout. With nothing on the child's path, it imported whatever copy was installed on the machine, so it could pass or fail on code nobody had changed.

## What changed

The child gets this checkout's `src` first on `PYTHONPATH`, and a test asserts the imported package sits under it. Test-only.

## Not covered

Other tests that start their own child were not audited.
