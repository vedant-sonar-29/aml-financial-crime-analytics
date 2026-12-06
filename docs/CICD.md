# CI/CD design, setup and demo guide

This document explains what the pipeline in `.github/workflows/ci-cd.yml` does, why each
decision was taken, how to switch it on in your own GitHub account, and how to demonstrate it.

## 1. What CI/CD means here

- **Continuous integration (CI):** every pull request and every push to `main` is checked
  automatically on GitHub's servers: lint, unit tests, model training with a quality gate,
  simulator tests, and a container build with smoke tests. A broken change is caught before
  it is merged.
- **Continuous delivery (CD):** when a change lands on `main`, the exact image that just passed
  all checks is published to GitHub Container Registry (GHCR). A version tag such as `v1.0.0`
  publishes a versioned image.
- **Deployment:** after publishing, a `Deploy` job notifies a hosting platform to pull the new
  image (optional, see section 5).

```mermaid
flowchart LR
    PR[Pull request] --> L[Lint]
    PR --> T[Unit tests]
    PR --> M[Model training + quality gate]
    PR --> J[Simulator Java]
    PR --> P[Simulator legacy Python]
    L & T & M & J & P --> D[Docker image: build + smoke test]
    D -->|push to main or tag v*| G[Publish to GHCR]
    G -->|main only| X[Deploy]
```

On a pull request the pipeline stops after the Docker build and smoke test. Publishing and
deploying only happen from `main` or a version tag.

## 2. Decision log

Every choice below has a reason. Where a reasonable alternative exists, it is listed with why it
was not used.

### Platform and structure

| Decision | Reason | Alternative not used |
|---|---|---|
| **GitHub Actions** | The brief is "testing and updating directly on GitHub". Workflows live in the repository, run on GitHub's servers, and need no extra server or account. | Jenkins or GitLab CI need infrastructure outside GitHub. |
| **One workflow with staged jobs** | `needs:` makes publishing and deploying structurally unreachable when any check fails, and the Actions page shows one pipeline graph, which is easy to explain. | Separate CI and CD files are common in large teams, but then a CD workflow needs `workflow_run` plumbing to know CI passed. |
| **Triggers: pull request, push to `main`, tags `v*`, manual** | PRs get full checking before merge. `main` gets publishing. Tags give versioned releases. `workflow_dispatch` allows a manual re-run for the demo. | Running only on `main` would find problems after they are merged. |
| **Independent jobs run in parallel** | Wall-clock time is the slowest job, not the sum. Failures are also easier to read: "Lint failed" is more useful than a long log. | A single sequential job is simpler but slower and gives poorer feedback. |
| **Concurrency: cancel superseded PR runs, never cancel `main`** | Saves minutes when a PR is pushed several times. A run on `main` may be publishing, and killing it half-way could leave tags inconsistent. | Always-cancel is simpler but risks interrupted publishes. |
| **`timeout-minutes` on every job** | A hung job (for example a container that never becomes healthy) cannot burn minutes for the default six hours. | |

### Reproducibility

| Decision | Reason | Alternative not used |
|---|---|---|
| **Exact version pins** in `requirements-*.txt` | A build that passed yesterday should behave the same today. The pins are the versions the tests were run with. This matters here: the dashboard still uses `use_container_width`, which Streamlit already warns is deprecated, so an unpinned upgrade could break it without any code change. | Ranges such as `>=2.16,<4` (the team repo) are friendlier but let CI change underneath you. |
| **Dependabot** (`.github/dependabot.yml`) | Pins go stale. Dependabot opens weekly pull requests for pip, GitHub Actions and Docker updates, and this very pipeline decides whether each is safe to merge. Pinning plus automated, tested upgrades is the standard pairing. | Manual upgrades get forgotten. |
| **One Python version (3.12), no matrix** | It is the interpreter in the Docker image, so "passes in CI" means "works in production". The pinned scientific stack (pandas 3, numpy 2) was only verified on 3.12, and a matrix would test versions nobody runs. | A matrix is right for a published library, not for an application with one runtime. |
| **Pip caching** (`setup-python` with `cache: pip`) | Installing mlflow and scikit-learn dominates the setup time. | |
| **Actions pinned to major tags** | Readable, and Dependabot raises PRs for new majors. | Pinning to commit SHAs is stricter supply-chain hardening and is the natural next step; it makes the file much harder to read. |

### Quality gates

| Decision | Reason | Alternative not used |
|---|---|---|
| **Lint with ruff, default rule set, notebooks and vendored simulator code excluded** | Ruff is one fast tool. The default rules catch real bugs (undefined names, unused imports, syntax errors). The notebooks are coursework deliverables and the simulator scripts are upstream IBM code, so a style gate there would block merges for reasons unrelated to the change. | A strict style gate across everything would fail on the first run and teach people to ignore red builds. |
| **Dashboard tests with Streamlit `AppTest`** | Runs the real `dashboard.py` headlessly in about a second: no browser, no flakiness. Three tests: it renders without exceptions, its headline KPIs equal the counts in the CSV files (a data-contract check), and it stops with a clear error when the data is missing. | Selenium/Playwright browser tests are slower and flakier for the same coverage. |
| **MLflow tests kept from the team code** | They already verify feature shape and absence of label leakage (1,446 accounts, 73 positives), that training logs runs and registers two model versions, and that the `champion` alias is served correctly. | |
| **Model quality gate (`ml/gate.py`)** | A pipeline that only checks that training ran would ship a worse model without complaint. The gate reads the training summary and fails the build if the champion's ROC-AUC, PR-AUC or top-20% coverage falls below a threshold. This turns model quality into a testable property, which is the heart of CI for ML. | Checking only "did training succeed" cannot catch a regression. |
| **Gate thresholds: ROC-AUC 0.80, PR-AUC 0.35, top-20% coverage 0.65** | Set below the measured baseline of the champion random forest (0.865, 0.429, 0.740), so normal library-version noise does not fail the build but a real regression does. Only the champion is judged, because that is the model the registry serves. They are CLI flags and one dictionary, so they are easy to tune. | A threshold at the baseline would flake; no threshold would catch nothing. |
| **MLflow tracking falls back to local SQLite; optional remote server via the `MLFLOW_TRACKING_URI` secret** | The pipeline works on a fresh fork with zero configuration, while a team with a shared MLflow server can point CI at it without changing code. | Requiring a server would make the first run fail. |
| **Upload the MLflow store and model artifacts (14 days)** | The run is inspectable afterwards: download the artifact, run `mlflow ui`, see the runs and registered versions CI produced. | |
| **`ml.score` runs after training** | Proves the registry round-trip (register, alias, load by alias, score), not only that models were trained. | |
| **Simulator Java job (Java 11, MASON jar registered with `install:install-file`) and legacy Python job (Python 3.7 container)** | The simulator is part of the project, so it is tested too. The Java version and the MASON step come from the team's own fix commit (`096fa06`): the bundled MASON jar is Java 11 bytecode and is not on Maven Central. The simulator's tests need `networkx 1.11`, which only runs on old Python, so they run in a throw-away 3.7 container instead of polluting the main environment. | |

### Packaging and delivery

| Decision | Reason | Alternative not used |
|---|---|---|
| **Slim base image, only the dashboard script and its five CSVs copied** | Smaller image and faster pushes. Roughly 7 MB of data instead of the 16 MB sample folder, with `.dockerignore` keeping the build context equally small. | Copying the whole repository would ship notebooks and the simulator into a dashboard image. |
| **Dependencies installed before code is copied** | Docker reuses the cached dependency layer until `requirements-dashboard.txt` changes, so code-only changes build in seconds. | |
| **Non-root user and a `HEALTHCHECK`** | A compromised web process should not be root. The health check lets any orchestrator notice a dead container. | |
| **Build once, test that image, push that same image** | What is deployed is byte-for-byte what was tested. Rebuilding for the push (as a build-twice pipeline does) could in theory produce something different. | |
| **Two-level smoke test: health endpoint, then an `AppTest` render inside the container** | Streamlit's health endpoint reports the server is up even if the app script would crash for a user, so health alone is not proof. The second step runs the dashboard inside the real image and checks that it produces metrics with no exception. | |
| **GitHub Container Registry (GHCR)** | Free, lives next to the code, and authenticates with the built-in `GITHUB_TOKEN`, so there is no password to create or leak. The image is linked to the repository automatically. | Docker Hub needs a separate account and stored credentials. |
| **Image tags: `latest` (main only), `sha-<commit>`, and semver on tags** | `latest` is what a host pulls. The commit tag gives exact traceability from a running container to code. Version tags give stable releases that can be rolled back to. | |
| **Publish only from `main` or `v*` tags, never from pull requests** | Anyone, including people from forks, can open a PR. Untrusted code must never push images or see secrets. | |

### Security

| Decision | Reason |
|---|---|
| **`permissions: contents: read` by default; `packages: write` only on the Docker job** | If a step is compromised it can do the least possible damage. |
| **`GITHUB_TOKEN` instead of a personal access token** | It is short-lived, scoped to the run, and nothing needs to be stored. |
| **Step outputs passed through `env:` rather than inlined into shell scripts** | Avoids GitHub Actions script injection. |

### Deployment

| Decision | Reason | Alternative not used |
|---|---|---|
| **`Deploy` job is gated on the Docker job, runs on `main` only, and uses a `production` environment** | The environment appears in the repository's Deployments tab, and you can add required reviewers to make deployment a manual approval. | |
| **Deployment is a webhook (`DEPLOY_HOOK_URL` secret), skipped with a notice when unset** | Hosting platforms such as Render can pull an image from GHCR and expose a deploy hook, so any of them can be plugged in without changing the pipeline, and the pipeline still goes green without one. Be clear about what this means: without the secret, continuous delivery ends at "image published". | Streamlit Community Cloud redeploys on every push by itself, but it does so regardless of whether the tests passed, which bypasses the gate. |

## 3. Switching it on in your GitHub

1. **Create an empty repository** on GitHub named `aml-financial-crime-analytics`. Choose
   **Public** if you can. Public repositories get free Actions minutes and public image pulls,
   and branch protection (step 5) is not available on private repositories on the free plan.
   Do not add a README or licence, so the first push is clean.
2. **Push the project:**
   ```bash
   cd aml-financial-crime-analytics
   git init -b main
   git add .
   git commit -m "Add AMLSim project with MLflow flow and CI/CD pipeline"
   git remote add origin https://github.com/<your-username>/aml-financial-crime-analytics.git
   git push -u origin main
   ```
3. **Open the Actions tab.** The first run starts by itself. If GitHub shows a button to enable
   workflows, click it. Replace `YOUR-USERNAME` in `README.md` so the badge works.
4. **Check the image.** After the first green run on `main`, the repository sidebar shows a
   package under **Packages**. Open its settings and set the visibility to Public if you want
   anyone to be able to `docker pull` it. If the publish step fails with a permissions error,
   open *Settings → Actions → General → Workflow permissions* and make sure workflows are
   allowed to run with the permissions the file requests.
5. **Protect `main`** so that testing on GitHub actually blocks bad merges:
   *Settings → Branches → Add branch protection rule* (or *Rules → Rulesets*) for `main`:
   - Require a pull request before merging.
   - Require status checks to pass. Select: `Lint`, `Unit tests`,
     `Model training and quality gate`, `Simulator (Java)`, `Simulator (legacy Python)`,
     `Docker image`. These names only appear in the list after each has run once.
6. **Optional secrets** (*Settings → Secrets and variables → Actions*):
   - `MLFLOW_TRACKING_URI`: send runs to a shared MLflow server instead of the local store.
     If your server needs credentials, also add `MLFLOW_TRACKING_USERNAME` and
     `MLFLOW_TRACKING_PASSWORD` to the `env:` blocks of the two MLflow steps.
   - `DEPLOY_HOOK_URL`: a hosting platform's deploy hook, which turns the `Deploy` job on.
7. **Optional approval gate:** *Settings → Environments → production → Required reviewers*.
   Deployments then wait for a person to approve them.

## 4. Demo script for presenting it

1. Show the green run on `main` (Actions tab): the graph, the **Model quality gate** table on
   the run summary page, the downloadable `mlflow-model-registry` artifact, and the published
   image under Packages.
2. Create a branch, for example `git switch -c demo/break-it`.
3. **Break the app:** in `AMLSim-master/dashboard.py` change `"sample"` in
   `DATA_DIR = BASE_DIR / "outputs" / "sample"` to `"missing"`, commit, push, and open a pull
   request. `Unit tests` goes red, `Docker image` is skipped because its prerequisites failed,
   merging is blocked, and nothing is published.
4. **Break the model:** in `ml/train.py` change `n_estimators=300,` to
   `n_estimators=1, max_depth=1,`. The code is still valid Python, but the random forest drops
   to ROC-AUC 0.65, so the registry's champion silently becomes the logistic regression
   (0.776). `Model training and quality gate` goes red and its summary page shows exactly which
   metrics missed their minimum. The ML unit test goes red too, because it asserts ROC-AUC above
   0.80. The gate is what protects you in a real pipeline, where nobody wrote a test for the
   particular way the model got worse.
5. Revert the changes, push, watch the checks go green, and merge.
6. Watch the run on `main`: the image is published, the `Deploy` job appears under
   Deployments, and `docker run -p 8501:8501 ghcr.io/<you>/aml-financial-crime-analytics:latest`
   serves the dashboard that was just merged.
7. Tag a release to show versioned images: `git tag v1.0.0 && git push origin v1.0.0`.

## 5. What was verified, and what only GitHub can verify

Checked while preparing this repository:

- `ruff check .` passes, and the **14 tests pass in a fresh virtual environment built only from
  the pinned requirements files**.
- The MLflow job's exact commands ran end to end: training, the gate, scoring the registered
  champion, and the produced artifacts, including the empty `MLFLOW_TRACKING_URI` case that
  occurs when the secret is not defined. The gate returns exit code 0 on a healthy model and
  exit code 1 with a clear table when a threshold is missed.
- The container layout was reproduced without Docker (same files, same folder structure, same
  start command): the health endpoint answered, the in-container render check found all six KPI
  metrics, and the Dockerfile's `HEALTHCHECK` command ran correctly.
- Both demo failures in section 4 were reproduced locally and behave as described, and a crashed
  app script really does leave Streamlit's health endpoint answering "ok", which is why the
  pipeline adds the render check inside the container.
- The workflow passes `actionlint` (GitHub's workflow static checker), and the YAML files parse.
- Git tracks every file the pipeline needs. This was a real risk: the original `.gitignore`
  rules ignored `outputs/` and `*.jar`, which would have silently kept the sample data and the
  MASON jar out of the repository.

**Not run here, so the first GitHub run is the real test:** the Docker build itself, the Maven
build of the Java simulator, the Python 3.7 simulator tests, the push to GHCR, and the actions
themselves. The Java and Python 3.7 jobs follow the team's pipeline, which was iterated against
real runs. `checkout@v7` and `setup-python@v7` were confirmed as current from public repositories;
the other action versions (`setup-java@v6`, the `docker/*` actions) are the ones the team's
pipeline used. If any job fails on the first run, open its log: the usual causes are an action
version, a missing Docker layer path, or a Maven dependency, and each is a one-line fix.

## 6. Known limitations and next steps

- `dashboard.py` uses `use_container_width`, which Streamlit has deprecated. It works on the
  pinned version (the warning is harmless), but replacing it with `width="stretch"` removes the
  risk when Dependabot proposes a newer Streamlit.
- Quality-gate thresholds are absolute. With a persistent MLflow server you could also compare
  against the previous champion and fail on any drop.
- Pin actions to commit SHAs for stricter supply-chain security.
- Add an automatic GitHub Release with notes when a `v*` tag is pushed.
- The simulator jobs run on every change. If CI time matters, add path filters so they only run
  when `AMLSim-master/src`, `scripts` or `pom.xml` change.
- `paramFiles/person_unique/` (generated simulator parameters) is excluded from git by the
  simulator's own `.gitignore` rules. It was in the original folder but is regenerated, so it was
  left untracked.
