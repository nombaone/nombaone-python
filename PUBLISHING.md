# Publishing `nombaone` to PyPI

Releases are **automated and merge‑triggered**. You never build, test, tag, or
upload by hand — a GitHub Actions workflow
([`.github/workflows/release.yml`](.github/workflows/release.yml)) runs on every
merge to `main`, and publishes to PyPI **only when the version number is new**.
Your only jobs are the few one‑time setup items below, then a one‑line change per
release.

---

## One‑time setup (~15 min, do these once ever)

- [ ] **Confirm the name is free.** Open <https://pypi.org/project/nombaone/>. If it
      says *404 Not Found*, you're good. If a page loads, the name is taken — tell
      engineering before going further.
- [ ] **Make a PyPI account** at <https://pypi.org/account/register/> and turn on
      2‑factor auth when prompted (required to publish).
- [ ] **Put the code on GitHub.** Create an empty repo named **`nombaone-python`**
      under the `nombaone` org at <https://github.com/organizations/nombaone/repositories/new>
      (don't add a README/license — the repo already has them), then push the
      existing code to it.
- [ ] **Turn on tokenless publishing (Trusted Publishing).** At
      <https://pypi.org/manage/account/publishing/>, under *Add a new pending
      publisher*, enter exactly:
      - PyPI Project Name: `nombaone`
      - Owner: `nombaone`
      - Repository name: `nombaone-python`
      - Workflow name: `release.yml`

That's it. No API tokens are ever created or stored.

---

## To ship a release (every time)

- In [`pyproject.toml`](pyproject.toml), change the one line `version = "0.1.0"`
  to the new number (`0.1.1` for a fix, `0.2.0` for features), and merge it to
  `main` (directly or via PR).

That's the whole release. On merge, GitHub runs the tests, builds, and uploads the
new version to PyPI automatically. Watch the **Release** run go green under
*Actions* (~2 min); within a minute of green, `pip install nombaone` serves it.

Merges that don't change the version publish nothing — the workflow sees the
version already exists on PyPI and skips the upload. And if any test fails, nothing
is published.

---

## If a release run fails (rare)

Open the failed **Release** run under *Actions* and read the red step:

- **A failing test/lint step** — the code is red; send the run link to engineering.
  Nothing was published.
- **Publish step failed** — usually the one‑time PyPI *pending publisher* isn't set
  up (or its repo/workflow fields don't match). Recheck the setup step above.

> Note: you can't overwrite a version on PyPI. To fix a bad release, bump to the
> next number and merge again — never reuse a number.
