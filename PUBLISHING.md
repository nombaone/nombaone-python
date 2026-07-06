# Publishing `nombaone` to PyPI

Releases are **automated**. You never build, test, or upload by hand — a GitHub
Actions workflow ([`.github/workflows/release.yml`](.github/workflows/release.yml))
does all of it when you publish a GitHub Release. Your only jobs are the few
one‑time setup items below, then a two‑step ritual per release.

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

1. **Set the version.** In [`pyproject.toml`](pyproject.toml), change the one line
   `version = "0.1.0"` to the new number (e.g. `0.1.1` for a fix, `0.2.0` for new
   features). Commit and push to `main`.
2. **Publish a GitHub Release.** On the repo's *Releases* page → *Draft a new
   release* → create a new tag **`v` + the same number** (e.g. `v0.1.1`) → write a
   short note → **Publish release**.

Done. GitHub then automatically runs the tests, builds, and uploads to PyPI. Watch
the **Release** run go green under the repo's *Actions* tab (~2 min). Within a
minute of green, `pip install nombaone` gives everyone the new version.

> The workflow refuses to publish if the tag (`v0.1.1`) and the `pyproject.toml`
> version (`0.1.1`) don't match, or if any test fails — so a broken or mislabelled
> release can't reach PyPI.

---

## If a release run fails (rare)

Open the failed **Release** run under *Actions* and read the red step:

- **"tag does not match version"** — you tagged `v0.2.0` but forgot to bump
  `pyproject.toml` (or vice‑versa). Fix the version line, push, delete the release
  + tag, re‑cut it.
- **"File already exists"** — that version was already published. PyPI never lets
  you re‑upload a number; bump to the next one and release again.
- **A failing test/lint step** — the code is red; send the run link to engineering.
  Nothing was published.
