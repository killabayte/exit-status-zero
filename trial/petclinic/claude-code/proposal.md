# Proposal: an ESZ pipeline for spring-petclinic

Studied at commit `3be767b` on `main`. Nothing of the repository was run and nothing was written into it. The change is in `change.diff`, and the same files are under `tree/`. **No command below has run yet.** They were derived from the repository's files and from the published sources of the plugin versions that it pins.

## Study

### 1. Units

One unit: the Spring Boot application at the root, a single Maven module (`pom.xml:5-13`, Spring Boot 4.2.0, Java 17). It yields one image through the image goal of its Spring Boot plugin (`pom.xml:219-248`, `README.md:43-49`).

The same sources have a second build, Gradle (`build.gradle`, `settings.gradle:1`). It is the alternative to Maven and could build the image with `bootBuildImage` (`build.gradle:76`). It is not used here.

### 2. Toolchain prerequisites

| Need | Pinned | Locator |
| --- | --- | --- |
| Java | 17; the enforcer accepts 17 **or newer** | `pom.xml:19`, `pom.xml:151-168` |
| Maven | 3.10.2, downloaded by the wrapper without a checksum | `.mvn/wrapper/maven-wrapper.properties:3` |
| MySQL, for `MySqlIntegrationTests` | `mysql:26.10`, started by Testcontainers | `MySqlIntegrationTests.java:46-48` |
| PostgreSQL, for `PostgresIntegrationTests` | `postgres:19.0`, started by `docker compose` on **host port 5432** | `docker-compose.yml:14-21`, `PostgresIntegrationTests.java:49-50` |

All other tests run without Docker.

### 3. Existing commands

| Command | Locator | What it runs and inherits |
| --- | --- | --- |
| `./mvnw -B verify` | `.github/workflows/maven-build.yml:29` | In `validate`: enforcer (`pom.xml:151`), formatter (`pom.xml:171-180`), nohttp Checkstyle (`pom.xml:184-213`). Then compile, all tests, package and the JaCoCo report (`pom.xml:251-266`) |
| `./mvnw test` | Maven lifecycle | The same three `validate` checks, compile, then 84 test methods in 18 classes. Reports go to `target/surefire-reports/TEST-*.xml`, the Surefire 3.6.1 default |
| `./mvnw spring-boot:build-image` | `README.md:48` | Forks the lifecycle up to `package`, so it runs all of the above, tests included |
| `./gradlew build` | `.github/workflows/gradle-build.yml:31` | The Gradle counterpart, with nohttp on the same configuration (`build.gradle:93-111`) |
| `./mvnw package -P css` | `pom.xml:297`, `README.md:103` | Regenerates the style sheets |

### 4. Existing CI

Three workflows, all for pushes and pull requests on `main`: Maven (`maven-build.yml`), Gradle (`gradle-build.yml`), and a Kubernetes deployment test limited to `k8s/**` (`deploy-and-test-cluster.yml:3-11`). None builds an image from the commit. `.github/dco.yml` and `README.md:176` ask for a `Signed-off-by` line in every commit.

### 5. Dockerfiles and image builders

No Dockerfile for the application, as `README.md:45` says. `.devcontainer/Dockerfile` is for Gitpod only. `docker-compose.yml` holds the two databases and does not build anything.

### 6. History

`for-each-ref` shows the default branch `main`, nine other remote branches and one tag, `1.5.x`, from 2017. The tag is lightweight. No release branch is in use.

### 7. Uncertain

Whether the tests, the formatter and nohttp pass today. Only a run shows that. The repository has no `AGENTS.md` or `CLAUDE.md`, so no file asked an agent to run something.

Next action: none, the choices are settled.

## Choices

All of these come from `choices.md`. No question was needed.

| Choice | The owner's words |
| --- | --- |
| Unit and image | "the one application at the root of the repository. One image, named `petclinic`" |
| Requirements | The four requirements and the priority are in the record, word for word except for the lead-in of the priority |
| Build | "Maven, through the wrapper"; "Java: 17, and no other version" |
| Tests | Mandatory, three scopes: MySQL, PostgreSQL, everything else. "A database test that was skipped is a missing result" |
| Formatter | Advisory, "stands by itself" |
| Other checks that stop the build | "remain mandatory" |
| SBOM | Advisory, for the digest that was tested |
| Image scan | Off: "We do not want a scan in this pipeline." |
| Coverage | Off, "coverage as a check" is left out |
| Out of scope | Gradle build, native image, style sheets, Kubernetes files and workflow, development container |
| Declined | Publication and deployment, release lines, a Dockerfile |

**Added by me, on your instruction "17, and no other version":** the mandatory check `java-17`. Without it the project's own rule would accept Java 21.

Still open: nothing that blocks acceptance. Three things for you to know or decide are under "Gaps".

Next action: none.

## Flow and versioning

| | Proposed | Evidence |
| --- | --- | --- |
| Mainline | `main` | `origin/HEAD` points to it; the owner's choice |
| Release lines | none | None in use; the owner's choice |
| Pull requests | verified only | Fixed in the contract |
| Version rule | `revision` | The only tag is lightweight and not a version; the owner's choice |

Worked example:

- **Pull request:** the run verifies GitHub's merge commit. The card names that commit and no version.
- **Merge to `main`** (`git push origin main`): the card names the commit on `main` and the digest of the image.
- **Release:** there is none. The commit is the identity. A tag such as `git tag -a v4.0.0 -m "4.0.0"` would bind no version.

Alternatives not chosen: `semver-tag`, because nobody asked for version numbers and no tag fits; release branches, because no older version is maintained.

Uncertain: the generated workflow also starts for every pushed tag. The template fixes that. The tag `1.5.x` starts nothing unless somebody pushes it again.

Next action: none.

## Tests and code quality

`COMMON` stands for `./mvnw -B -ntp -Dspring-javaformat.validate.skip=true -Dcheckstyle.skip=true -Dsurefire.timeout=900`. The full text of each command is in `ci/verify`.

| Check | Mode | Step and command | What it covers | Report |
| --- | --- | --- | --- | --- |
| `java-17` | mandatory | `java-17`: `./mvnw --version`, must say 17 | The Java that Maven really uses | none |
| `project-rules` | mandatory | `project-rules`: `./mvnw … clean validate`, formatter off | Enforcer and nohttp Checkstyle, and whatever is bound to `validate` later | none |
| `format` | advisory | `format`: `./mvnw -B -ntp spring-javaformat:validate` | The formatter alone | none, the log lists violations |
| `tests-rest` | mandatory | `test-rest`: `COMMON -Dsurefire.excludes=… test` | 80 methods in 16 classes | `target/surefire-reports/TEST-*-rest.xml` |
| `tests-mysql` | mandatory | `test-mysql`: `COMMON -Dtest=MySqlIntegrationTests test` | 2 methods | `target/surefire-reports/TEST-*-mysql.xml` |
| `tests-postgres` | mandatory | `test-postgres`: `COMMON -Dtest=PostgresIntegrationTests test` | 2 methods | `target/surefire-reports/TEST-*-postgres.xml` |
| `coverage` | off | none | | |

The modes are the owner's. `java-17` is explained under "Choices".

**What I decided, and why**

- **Three checks for three scopes.** Each scope has its own Maven run, so each has its own exit status and none can stand in for another.
- **Selection.** `test-rest` is Surefire's default selection minus the two database classes, so a new test class lands there by itself. The property replaces Surefire's default exclude for nested classes, so the command repeats it. If a database class is renamed, its step fails with "No tests matching pattern".
- **Separate reports.** Surefire has no property for the report directory. `surefire.reportNameSuffix` gives each scope its own file names instead.
- **Fresh results.** `project-rules` begins with `clean`, which **deletes `target/`**. Surefire has no result cache, and the checker credits only files that the step itself wrote.
- **Skipped database tests.** Both classes skip silently when Docker is absent. The checker already treats a scope with only skipped cases as missing. The two database steps also fail when a single case was skipped.
- **The formatter** is switched off in every lifecycle run with its own property and runs as a separate goal. A violation therefore stops nothing.
- **nohttp** runs once, in `project-rules`. It is skipped in the later steps, so a violation still fails the run but does not hide the test results.
- **Order.** Quick checks first, then the tests without a database, MySQL, PostgreSQL, the image.
- **Time limits.** 15 minutes per test step, including the download of the database image; 120 seconds for the smoke test; 60 minutes for the whole job on GitHub, fixed by the template. `ci/verify` has no overall limit of its own, so on the arm64 machine start it with `timeout 3600 ci/verify`.

**The databases: what they need and what they leave behind**

| | Needs | Leaves behind |
| --- | --- | --- |
| MySQL | Access to the Docker daemon, a free random port. Testcontainers also starts its cleanup container `testcontainers/ryuk:0.14.0` | The pulled images. Ryuk removes the containers |
| PostgreSQL | The Compose plugin v2 and **host port 5432 free**, because `docker-compose.yml:16-17` fixes it | The pulled image |

Spring Boot by itself only *stops* the PostgreSQL container and leaves it with its volume and network. The step therefore uses a Compose project name of its own (`esz-postgres-…`) and removes exactly that project at the end. Your own Compose containers are not touched, but one that holds port 5432 makes the step fail. After a hard kill (`kill -9`) the project remains; `docker compose ls --all` shows it.

By my reading MySQL may start twice: once for the test class, once for the bean in `MysqlTestApplication.java`, which shares the package and the `mysql` profile. That matters for the 8 GB machine. The steps run one after the other for the same reason.

Not split: compilation is part of each test step, so a compile error fails all three. The project's JaCoCo agent also still runs with the tests, as in `./mvnw test`. Coverage is switched off as a check, so its result is not read.

Next action: accept, then a first run.

## Containerisation

**Builder: kept.** The documented goal, `./mvnw spring-boot:build-image`, with the name of the run and `publish=false`. It loads the image into the local daemon and pushes nothing.

**It does not test again.** The goal would repeat all tests during `package`. They already ran in their own steps on the same checkout, so the step has `-DskipTests`.

| Point | Finding |
| --- | --- |
| Base | Default builder `paketobuildpacks/ubuntu-resolute-builder:latest` and run image `ubuntu-resolute-run-tiny`. Both exist for arm64 and amd64. **Not pinned:** the same commit can give another image next month |
| Java | The buildpack reads the version from the manifest of the jar, which says 17 because the build runs on 17. Its fallback is the next major version if it no longer offers 17 |
| User | Non-root: the run image sets `1002:1001` |
| Layers | The buildpack separates the runtime, dependencies and application. No build tool ends up in the final image |
| Size | The run image is about 8 MB compressed. The Java runtime and the dependencies dominate |
| Context | The packaged application only, not the source tree or `.git` |

**Optimisation: none proposed.** The image already has a minimal, non-root base, which fits the priority "a small image". Pinning the builder by digest would make builds more repeatable, but somebody would have to update it. That is an unverified option, not part of this change.

**Smoke test.** The pipeline starts the image by its digest, with no environment and no other service. The application then uses its built-in H2 database (`application.properties:2`). `GET /` on port 8080 must return 200 and contain:

> `PetClinic :: a Spring Framework demonstration`

This is the page title (`messages.properties:35`, used in `fragments/layout.html:12`). It proves that the application started, the template was rendered and the messages were loaded. The language is fixed to English unless a request changes it (`WebConfiguration.java:50`). The title is on every page, but only the start page answers at `/`. The heading "Welcome" belongs to the start page alone but is too common a word to identify the application.

**Left behind:** the builder and run images, and two cache volumes `pack-cache-*` per run, because the image name differs in every run. On a machine that is kept, remove them now and then: `docker volume ls --filter name=pack-cache-`.

Next action: accept, then a first run.

## Security evidence

| Item | Mode | Detail |
| --- | --- | --- |
| `sbom-petclinic` | advisory, owner | Syft 1.58.0 pinned by digest (arm64 and amd64), format SPDX JSON, scope `final-image`, written to `ci-out/reports/petclinic.spdx.json` |
| `image-scan` | off, owner | "We do not want a scan in this pipeline." |

The SBOM step runs after the smoke test and reads the image from the registry of the run by the tested digest. The checker rejects an SBOM that names anything else. I chose Syft with SPDX because it is the combination the checker is tested with, and it needs no credential.

Not available: a vulnerability result, a signature or provenance (nothing is published), and production readiness. The image exposes all actuator endpoints over HTTP (`application.properties:19-21`, where a comment says not to do this in production). That is harmless while nothing is published.

No step needs a secret. Images come from Docker Hub without a login, so its limit for anonymous downloads applies.

Next action: none.

## The change

| File | Why |
| --- | --- |
| `.esz/project.json` | The record of your choices. Never executed |
| `ci/verify` | The pipeline: eight steps, then the verdict |
| `ci/esz/` (8 files) | Helper, checker and trigger renderer, copied unchanged from the skill |
| `.github/workflows/esz-ci.yml` | The GitHub trigger, rendered from the record |
| `src/checkstyle/nohttp-checkstyle-suppressions.xml` | Two added lines, explained below |

`pom.xml`, `build.gradle`, the sources and the existing workflows stay as they are.

**Effect on the project's own checks.** nohttp reads every file in the repository, in Maven (`pom.xml:207-208`) and in Gradle (`build.gradle:96`), so it also reads the new ones. I applied its published pattern and allowlist to the proposed files with a small script:

1. `ci[\\/]esz[\\/]LICENSE$`: the Apache licence text contains two `http://www.apache.org/…` addresses. **Without this line both existing builds would fail.** All other new files pass and stay under the rule, so the exception covers this one file.
2. `ci-out[\\/].*`: the output of a run. Git ignores it. An SBOM and logs contain addresses that nobody here controls, so without this line `./mvnw test` could fail after a local `ci/verify`. It is not needed for a fresh checkout. Strike it if you prefer to delete `ci-out/` by hand.

The formatter reads only Java files, and the change has none. The real results of the project's checks on these files are unverified until a run.

## Gaps

**For you to know or decide**

1. **arm64 and GitHub differ.** The generated workflow runs on `ubuntu-latest`, which is amd64. Your first accepted run is on arm64, so start `ci/verify` there by hand. Each run proves the image of its own platform only.
2. **Work is done twice on GitHub.** The existing Maven and Gradle workflows continue. The new one covers what the Maven workflow does, except that the formatter no longer blocks there. As long as `maven-build.yml` remains, a formatter violation still turns that workflow red.
3. **Not reproducible to the byte.** The Paketo builder and the two database images are referenced by tag. The Maven download has no checksum.

**What only a run can show**

- Whether the tests, nohttp and the formatter pass today.
- Whether the memory of 8 GB is enough, and how long a run takes.
- Whether the image starts within 120 seconds on arm64.
- Whether Syft's document names exactly one subject for this image.

**Assumed**

- The Compose plugin is installed for the whole system and not only in one home directory. The recommended trial uses an empty home and would not find it otherwise.
- The checkout is not below a directory named `build`, `target` or `node`. The project's existing exceptions match the whole path and would silently switch nohttp off (`nohttp-checkstyle-suppressions.xml:7-9`).

## To accept

Your yes does two things in the repository:

1. It copies the files under `tree/` to the same paths. One existing file changes, the nohttp exceptions. `ci/verify` must stay executable.
2. It writes the baseline `.esz/accepted.json`:

```sh
python3 ci/esz/check.py accept \
  --input pom.xml \
  --input mvnw \
  --input .mvn/wrapper/maven-wrapper.properties \
  --input docker-compose.yml \
  --input src/checkstyle/nohttp-checkstyle.xml \
  --input src/checkstyle/nohttp-checkstyle-suppressions.xml \
  --input src/main/resources/application.properties \
  --input src/main/resources/messages/messages.properties \
  --input src/main/resources/templates/fragments/layout.html
```

Nothing is committed unless you ask, and nothing is pushed. A commit needs a `Signed-off-by` line (`git commit -s`).

The first run is a separate step. It executes the project's build with the rights of the account that starts it, so use a machine or account without registry logins, tokens or keys.
