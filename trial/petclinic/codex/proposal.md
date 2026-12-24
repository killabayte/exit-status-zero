# PetClinic CI proposal

**Decision requested** — Approve 11 new files and one change to the shared NoHTTP suppressions. The pipeline would verify the full Maven suite on Java 17, require three separate sets of evidence and boot one local image by digest. Formatting and the final-image inventory are advisory. There is no publication.

The ESZ record and workflow have passed static validation. The repository, tests and images have not run. This is an initialisation. Neither ESZ record was present in the working tree.

## Study

### 1. Units

One deployable application lives at `.`. Its Maven coordinates are `org.springframework.samples:spring-petclinic:4.0.0-SNAPSHOT`, with the Spring Boot 4.2.0 parent and no child modules (`pom.xml:5–19,147–287`). Gradle describes the same application (`settings.gradle:1`, `build.gradle:1–22,35–59`). The entry point is `src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java:28–34`. The two builds can produce JVM images. A file inventory outside `.git` found no other application manifest, separate frontend or application Dockerfile. The development environment has its own image, described below.

For file references below, `T/` means `src/test/java/org/springframework/samples/petclinic/`, `M/` means `src/main/java/org/springframework/samples/petclinic/`, and `R/` means `src/main/resources/`. Paths in commands are literal.

### 2. Toolchain prerequisites

- The POM requires at least Java 17 (`pom.xml:19,149–168`). Both Java workflows select Temurin 17 (lines 16–27 in each). Gradle requests toolchain 17 (`build.gradle:18–22`). The Maven wrapper is 3.3.4, script-only, fetching Maven 3.10.2 (`.mvn/wrapper/maven-wrapper.properties:1–3`). It uses wget, curl or Java, plus unzip or tar (`mvnw:47–75,179–222,252–256`). The alternative Gradle wrapper pins 9.9.3 (`gradle/wrapper/gradle-wrapper.properties:3`). Its configuration cache is disabled for NoHTTP (`gradle.properties:1–4`).
- H2 is a runtime dependency and the default database (`pom.xml:71–75`, `R/application.properties:1–4`, `README.md:62–68`). The ordinary tests and the image can use it without services. The two special suites require Docker. Testcontainers provides MySQL and Boot invokes Docker Compose for PostgreSQL (`pom.xml:125–144`, `README.md:97–99`, `T/MySqlIntegrationTests.java:39–48`, `T/PostgresIntegrationTests.java:49–64`). Without Docker, compilation and the remaining tests can still yield evidence. Full verification cannot succeed.
- No Docker, Compose or Python version pin was found in the application manifests, wrappers or existing workflows. The ESZ additions and runner assumptions are listed below.

### 3. Existing commands

| Command | Locator | Behavior and inherited checks |
| --- | --- | --- |
| `./mvnw spring-javaformat:validate` | `pom.xml:36,169–181` | Direct plugin goal. Version 0.0.48 also runs during lifecycle validation and can stop the existing build. |
| `./mvnw validate` | `pom.xml:29–36,149–214`, `src/checkstyle/nohttp-checkstyle.xml:5–9` | Maven lifecycle with the Java minimum, formatter and repository-wide NoHTTP Checkstyle. Checkstyle 12.3.1, Maven plugin 3.6.0 and NoHTTP 0.0.11. |
| `./mvnw test` | `pom.xml:5–19,115–145,147–285` | Default JAR lifecycle through validation, resources, compilation and Surefire. JaCoCo prepares its agent. Default XML is `target/surefire-reports/TEST-*.xml`. No local Surefire override, retry setting or Failsafe execution found. |
| `./mvnw package`, `./mvnw -B verify`, `./mvnw install` | `pom.xml:219–285`, `.github/workflows/maven-build.yml:28–29`, `.gitpod.yml:5` | Successive lifecycle phases inherit tests and earlier checks. Boot adds build info and packages the application. JaCoCo reports at prepare-package, with no coverage threshold. Git metadata extraction tolerates failure. The project declares CycloneDX for application metadata. Install also writes to the local Maven repository. |
| `./mvnw package -P css` | `README.md:101–103,132–138`, `pom.xml:295–345` | Adds Bootstrap unpacking and Sass compilation in generate-resources. The IDE notes mention plain generate-resources, but the explicit CSS profile contains these executions. |
| `./mvnw spring-boot:run`, `./mvnw spring-boot:build-image` | `README.md:25–36,43–56`, `pom.xml:219–248` | Local development server and the documented image goal. The latter forks through package and normally runs tests again. |
| `./gradlew build`, `./gradlew test`, `./gradlew bootRun`, `./gradlew bootBuildImage` | `.github/workflows/gradle-build.yml:28–31`, `README.md:30–36`, `build.gradle:1–13,61–126` | Java build includes assembly and check tasks, JUnit Platform tests, formatting and NoHTTP. Test finalizes with JaCoCo reporting. Standard XML goes under `build/test-results/test/`. Boot runs or builds the JVM application. AOT checks listed in the script are disabled. |
| `docker compose up mysql`, `docker compose up postgres` | `README.md:70–95`, `docker-compose.yml:1–21` | Manual development services. Neither command needs to be run ahead of ESZ. |

The Maven and Gradle phases above include build-tool defaults where the repository has no explicit binding. The [Surefire goal reference](https://maven.apache.org/surefire/maven-surefire-plugin/test-mojo.html) documents report and selection defaults. The JMeter plan at `src/test/jmeter/petclinic_test_plan.jmx:2–4,32` has no invocation in the workflows or build manifests. The native plugin and IDE-only profile are at `pom.xml:215–218,346–411`. The commands in documentation were read as data. No repository agent instructions were preloaded or found.

### 4. Existing CI

- `.github/workflows/maven-build.yml:6–29` and `.github/workflows/gradle-build.yml:6–31` run on pushes and pull requests into main on ubuntu-latest. Each checks out, sets up Java 17 and caches dependencies, then runs the corresponding build above.
- `.github/workflows/deploy-and-test-cluster.yml:3–30` limits the same events to `k8s/**`, creates a Kind cluster, applies the manifests and waits up to 180 seconds per pod selector. The manifests reference `postgres:19.0` and `dsyer/petclinic` (`k8s/db.yml:44`, `k8s/petclinic.yml:33`). These are independent of this proposal.
- The contribution policy also requests signed-off commits (`README.md:174–177`, `.github/dco.yml:1–2`). No CI workflow is replaced.

### 5. Dockerfiles and image builders

The application uses Boot buildpacks with Spring Cloud Bindings disabled for compatibility (`pom.xml:219–230`, `build.gradle:70–78`). The sole Dockerfile, `.devcontainer/Dockerfile:1–11`, builds a Java development workspace for Gitpod (`.gitpod.yml:1–5`). The actual dev container starts from an Ubuntu 24.04 development image with Java and Docker features (`.devcontainer/devcontainer.json:1–11`). The only Compose file supplies databases from upstream images, with no build context (`docker-compose.yml:1–21`). No Jib configuration or Dockerfile for the app was found in the root build files or tree.

### 6. History

Git was read with the study skill's no-pager, disabled hooks, monitor and signature settings. The following are the subcommands used.

- `symbolic-ref HEAD` and `symbolic-ref refs/remotes/origin/HEAD` select main and origin/main. `log -5 --format='%H %cs %s'` puts HEAD at `3be767b4d6ebde5e331302c546d31a3e6884737c` on 2026-12-14. See also `README.md:154–158`.
- `for-each-ref --format='%(refname) %(objecttype) %(objectname:short) %(*objectname:short)' refs/heads refs/remotes refs/tags` shows only local main. Other remote branches are 3310, detached, efficient-webjars, gh-pages, gradle-remove-redundancies, hacking/mysql, spring-ai, springboot3 and wavefront. No explicit release line was found. The only tag, `1.5.x`, points directly to commit `c36452a`. It is lightweight.

### 7. Uncertain

Reading cannot establish the resolved parent bindings, actual case counts, container availability on arm64, page response or image size. Local refs describe this checkout only. No project command ran.

Next action: Apply the supplied owner decisions.

## Choices

| Decision | Source | Owner's words or proposed assumption |
| --- | --- | --- |
| Evidence | choices file, lines 5–8 | Every change ends in an image that is made from the tested commit and answers over HTTP. The application is tested against both databases that it supports beside the built-in one. A run without them does not count as verified. The tests really run, every time. An old result does not count. No step needs a secret. |
| Unit and priorities | choices file, lines 9–10 | One image, named `petclinic`. Reliable evidence comes before a short run, and a small image before an easy debugging session. |
| Build | choices file, lines 14–15 | Maven, through the wrapper of the repository. Java: 17, and no other version. |
| Tests | choices file, lines 16–20 | Mandatory, in three scopes, each with its own fresh report. MySQL: `MySqlIntegrationTests`. PostgreSQL: `PostgresIntegrationTests`. Everything else. A database test that was skipped is a missing result, and not a passed one. |
| Analysis | choices file, lines 21–22 | `spring-javaformat:validate` is advisory and stands by itself. All other checks that stop the project's own build remain mandatory. |
| Inventory and scan | choices file, lines 23–24 | SBOM of the final image: advisory. It names the image by the digest that was tested. Image scan for vulnerabilities: off. “We do not want a scan in this pipeline.” |
| Builder | choices file, lines 28–29 | With the image goal of its Spring Boot plugin. No Dockerfile is added. The goal itself publishes nothing. |
| Probe | choices file, lines 33–34 | The application starts by itself, with its built-in database and no other service. Require `GET /` to return HTTP 200 and a distinctive, fixed text from the start page. |
| Delivery | choices file, lines 38–41 | The mainline is `main`. Pull requests are verified only. There are no release lines. Versions follow the rule `revision`. The image stays in the disposable registry of the run, and nothing is deployed. |
| First trial | choices file, line 45 | Linux on arm64, with 4 processors and about 8 GB of memory for everything together. |
| Outside ESZ | choices file, line 49 | The Gradle build, a native image, the generation of the style sheets, the Kubernetes files and their workflow, the development container, and coverage as a check. |
| Implementation | choices file, line 53 | “Decide these, and say in the proposal what you decided and why.” The commands, report split, services, limits and tools follow below. |
| Environment and extra checks | assumed | Match existing Temurin runs, use Python 3.12 for ESZ, keep existing workflows, add no secret scanner or load-test gate. |

**Open** — The assumed choices are reversible. The runner's available tools, port, resources and pull access remain unverified. The template's event and runner constraints are detailed below. There is only one application unit, so there is no omitted application module to list.

Next action: Tie every result to its checkout and runnable image.

## Flow and versioning

Use short-lived branches into `main`, verify pull requests and main pushes, and maintain no release branches. This matches the two symbolic refs, the branch inventory and `choices.md:38–41`. With **revision**, the identity is the tested Git commit plus the registry manifest digest. A release version is never bound. The existing `1.5.x` is neither annotated nor a three-number semantic version.

### Worked example

These are illustrative operator commands for a committed change, never executed during this review. A PR uses the actual checkout, which may be GitHub's test merge. After merging, a fresh mainline run resolves its own digest even if the commits coincide.

| Event | Example | Reported identity |
| --- | --- | --- |
| PR into main | `git push -u origin HEAD:petclinic-fix` followed by `gh pr create --base main --head petclinic-fix --fill` | `git rev-parse HEAD` in the PR checkout, its petclinic digest, version null. No publication. |
| Merge | `gh pr merge petclinic-fix --merge`, then `git fetch origin main` and `git rev-parse origin/main` | The checked-out main commit and its freshly resolved digest, version null. For the observed HEAD the temporary tag would be `esz-3be767b4d6eb` (`ci/esz/check.py:1015–1016`). |
| Hypothetical release outside ESZ | `git tag -a v1.4.0 -m "Release 1.4.0" origin/main` and `git push origin v1.4.0` | No ESZ verification or release on the tag. The preceding main result retains its commit and digest. A local verification at that commit still binds no version. |

The renderer emits all tag pushes and unfiltered PRs (`.github/workflows/esz-ci.yml:6–12,36–45`). The body exits before ESZ starts on tag events and PRs targeting other branches (`ci/verify:9–18`). The job can still check out and install tools, then show no card. Existing tags alone start no run. No other branch push is selected.

**Alternatives.** Annotated semver tags would require a new tagging practice and a need for readable release versions. Neither is present. Maintaining release branches would add backports and parallel verification without a requested maintenance line. The historical tag remains untouched. Remote branch protection and the actual PR checkout ref remain unverified.

Next action: Make each test scope independently necessary for a green run.

## Tests and code quality

| Check | Kind and mode | Producer and exact command | Inheritance, scope and evidence |
| --- | --- | --- | --- |
| clean-java17 | Analysis, mandatory under owner requirements 5, 7 and 15 | prepare, command A | Clean Git checkout, exact Java 17 and Maven clean. Exit status. |
| spring-javaformat | Analysis, advisory by owner | format, command B | Direct formatter goal only. Exit and `ci-out/steps/format/log.txt`. |
| maven-verify | Analysis, mandatory by owner | verify, command C | Java Enforcer, NoHTTP, compile, tests, packaging and verify. Shared exit status, including cleanup. |
| petclinic-tests | Test, mandatory by owner | verify, command C | MySQL, PostgreSQL and other. All three report paths below must independently prove execution. |
| coverage | Analysis, off by owner | No coverage gate | JaCoCo preparation and reporting remain inherited. No threshold or coverage result is scored. |

### Commands in execution order

**A · prepare** (`ci/verify:20–22`). A dirty checkout or failed clean would undermine the commit and freshness claims. Require a disposable clean checkout and check the JVM selected via JAVA_HOME or PATH before Maven. Clean deletes old target output before ESZ observes tests. A preparation failure goes straight to the failed card.

```sh
changes=$(git status --porcelain --untracked-files=all) && test -z "$changes" && "${JAVA_HOME:+$JAVA_HOME/bin/}java" -XshowSettings:properties -version 2>&1 | grep -E "^[[:space:]]*java[.]specification[.]version = 17$" && timeout -k 30s 4m ./mvnw -B -ntp clean
```

**B · format** (`ci/verify:23`, `pom.xml:169–181`). Run the declared goal alone. Its exit is advisory, so a violation is visible while tests and image creation proceed. Both later lifecycle invocations use only the [formatter's validation skip property](https://github.com/spring-io/spring-javaformat). No POM change, global Checkstyle bypass or ignore-failures flag is needed.

```sh
timeout -k 30s 4m ./mvnw -B -ntp spring-javaformat:validate
```

**C · verify** (`ci/verify:25–27`, `pom.xml:149–285`). One full lifecycle call preserves Maven's own selection, including nested JUnit classes and singular test names. It also retains package and verify failures. The shared producer serves two mandatory checks. Running separate filtered suites would require maintaining a second discovery rule. There is no conflict of modes.

```sh
id=$(python3 -I -c "import uuid; print(uuid.uuid4().hex)") || exit 1; export COMPOSE_PROJECT_NAME="esz-$id"; echo "$COMPOSE_PROJECT_NAME"; cleanup() { timeout -k 10s 60s docker compose -f docker-compose.yml -p "$COMPOSE_PROJECT_NAME" down --volumes || exit 1; }; trap cleanup EXIT; trap "exit 1" HUP INT TERM; timeout -k 30s 20m ./mvnw -B -ntp -Dspring-javaformat.validate.skip=true -DfailIfNoTests=true -DforkCount=1 -DreuseForks=true -Dsurefire.rerunFailingTestsCount=0 verify; rc=$?; mkdir -p target/esz-db || exit 1; for suite in MySqlIntegrationTests PostgresIntegrationTests; do file="TEST-org.springframework.samples.petclinic.$suite.xml"; test -f "target/surefire-reports/$file" || continue; mv "target/surefire-reports/$file" "target/esz-db/$file" || exit 1; python3 -I -c "import sys, xml.etree.ElementTree as ET; sys.exit(ET.parse(sys.argv[1]).find(\".//skipped\") is not None)" "target/esz-db/$file" || { echo "Missing complete execution of $suite"; mv "target/esz-db/$file" "target/esz-db/$file.incomplete" || exit 1; }; done; exit "$rc"
```

### How the reports prove execution

| Required scope | Exact report location | What gets counted |
| --- | --- | --- |
| mysql | `target/esz-db/TEST-org.springframework.samples.petclinic.MySqlIntegrationTests.xml` | Only the MySQL class (`T/MySqlIntegrationTests.java:39–67`). |
| postgresql | `target/esz-db/TEST-org.springframework.samples.petclinic.PostgresIntegrationTests.xml` | Only the PostgreSQL class (`T/PostgresIntegrationTests.java:49–86`). |
| other | `target/surefire-reports/TEST-*.xml` | Every remaining suite, including `T/system/I18nPropertiesSyncTest.java:25,39` and nested tests in `T/owner/PetControllerTests.java:107,214` and `T/owner/PetValidatorTests.java:87`. |

A static count under `T/` found 18 top-level test files and 84 plain `@Test` annotations, split 2 MySQL, 2 PostgreSQL and 80 other. These are review counts only. There is no fixed class allowlist. The two database XML files are moved byte-for-byte before the producer finishes, leaving a disjoint remainder. Any database XML containing a skipped case, even one alongside a pass, or failing the XML check is kept locally with the suffix `.incomplete` outside credited paths. A missing file stays missing. No counts are rewritten. The ESZ card reports a missing scope and the step log identifies incomplete suites. The two database classes can otherwise silently skip via `disabledWithoutDocker` or `assumeTrue`.

`ci/esz/lib.sh:12–22,38–48` resets ci-out and observes files on each side of the producer. `ci/esz/check.py:501–542,701–757,1373–1382` checks freshness, exclusivity, failures, retries and execution, then keeps credited XML under `ci-out/reports/petclinic-tests/`. Zero executed, stale, removed, replaced or overlapping evidence cannot establish a scope on its own. Maven's failure status survives report handling. The image invocation neither cleans nor retests. No retry or cached test result is requested.

### Database lifecycle and resource limits

- **MySQL** uses the mysql profile and a JUnit-managed `mysql:26.10` Testcontainer with a service connection and a dynamically mapped port (`T/MySqlIntegrationTests.java:39–48`, `R/application-mysql.properties:1–7`). It needs daemon access, image pulls and support for Testcontainers cleanup. Its container should be removed at test shutdown. No host MySQL installation or fixed 3306 is required. The Compose mysql service with the bind mount at `docker-compose.yml:2–13` is unused.
- **PostgreSQL** explicitly enables Compose in tests and requests force recreation, renewed anonymous volumes and only the postgres service (`T/PostgresIntegrationTests.java:49–51`). `docker-compose.yml:14–21` maps `postgres:19.0` to **host TCP 5432**, with disposable development values. Use an isolated host with that port free and no conflicting jobs. The mapping can expose the test DB beyond loopback. `R/application-postgres.properties:1–7` selects its SQL init. [Boot normally stops services](https://docs.spring.io/spring-boot/reference/features/dev-services.html), which can leave containers and volumes. A [unique Compose project](https://docs.docker.com/compose/how-tos/environment-variables/envvars/) is logged and a shell trap requests [down with volumes](https://docs.docker.com/reference/cli/docker/compose/down/) only for that project on ordinary exit, Maven failure and handled signals. Cleanup errors fail the step. A hard kill or daemon loss can leave resources. Downloaded images, Maven dependencies and buildpack caches can remain. No global pruning.
- One reusable Surefire fork and serial Maven commands limit concurrent JVMs on four cores and roughly 8 GB. Boot contexts and database services can overlap within the fork. The first run must check memory, database startup, Docker networking, platform support, discovery and the actual XML. The clean and format calls each allow 4 minutes, verification 20, and Compose teardown 60 seconds. GNU timeout adds kill grace of 30 seconds for Maven and 10 for teardown. These are proposed cold-start budgets.

Next action: Package the same checkout once into the local daemon and probe its resolved manifest.

## Containerisation

### petclinic

Keep the documented [Spring Boot Maven image goal](https://docs.spring.io/spring-boot/maven-plugin/build-image.html) (`README.md:43–56`, `pom.xml:219–248`). It knows how to package the Boot archive and already disables incompatible cloud bindings. Command D at `ci/verify:30` checks the working tree again, uses the daemon platform, sets the run-specific local image name and explicitly disables plugin publication.

```sh
test -n "$ESZ_REGISTRY" && test -n "$ESZ_TAG" && changes=$(git status --porcelain --untracked-files=all) && test -z "$changes" && timeout -k 30s 20m ./mvnw -B -ntp -Dspring-javaformat.validate.skip=true -DskipTests -Dspring-boot.build-image.publish=false -Dspring-boot.build-image.imagePlatform="$ESZ_PLATFORM" -Dspring-boot.build-image.imageName="$ESZ_REGISTRY/petclinic:$ESZ_TAG" spring-boot:build-image
```

The goal forks package, revalidating Enforcer and NoHTTP. Java Format remains separate and `-DskipTests` prevents a second Surefire run from replacing evidence. Test compilation and the normal build metadata and packaging work can still run. Allow 20 minutes plus 30 seconds termination grace for a cold buildpack pull and build.

| Aspect | Assessment and evidence |
| --- | --- |
| Base and maintenance | No builder or run image override in `pom.xml:222–230`. The [Boot 4.2.0 defaults](https://docs.spring.io/spring-boot/maven-plugin/build-image.html) identify `paketobuildpacks/ubuntu-resolute-builder:latest` and `paketobuildpacks/ubuntu-resolute-run-tiny:latest`. These follow upstream updates and can change. They are unpinned. Actual maintenance, patch level and arm64 manifests need verification. |
| Runtime and user | Boot targets Java 17 (`pom.xml:19,239–244`). [Paketo Java](https://paketo.io/docs/reference/java-reference/) normally contributes a JRE to the launch image. Expect a non-root CNB process with writable temporary space for the JVM and embedded server. H2 is in memory (`README.md:64–66`). Verify UID, writable paths and absence of compiler and package caches by inspecting the built image. |
| Layers and size | Boot packaging and buildpacks separate build tools, runtime and application layers. Expect the JRE, Spring and persistence dependencies, web assets and three database drivers to dominate (`pom.xml:39–113,219–248`). Check actual layer boundaries and size after a run. |
| Context | The plugin consumes the packaged archive. No Dockerfile context sends the checkout, .git directory or local Docker configuration. Git and build metadata can be packaged deliberately (`pom.xml:231–248,269–285`). Inspect packaged resources before relying on any absence-of-secrets claim. |

**Unverified assessment.** Retain the small default runtime and existing layer strategy. The owner prioritizes small images and this approach adds no debug tooling. No competing build or measured savings are claimed.

**Probe.** ESZ alone pushes to its loopback registry, resolves the runnable manifest for the daemon platform, pulls that digest and runs the normal entry point with embedded H2. It requires **GET / on container port 8080, HTTP 200 and the literal `PetClinic :: a Spring Framework demonstration`**, with redirects disabled. The recorded JVM language and country select English fallback messages. No active external database profile, extra peer or alternate command is supplied.

`M/system/WelcomeController.java:25–27` maps the root to `R/templates/welcome.html:3–10`. Its layout uses `layoutTitle` at `R/templates/fragments/layout.html:12`. `R/messages/messages_en.properties:1` falls back to `R/messages/messages.properties:35`. The title is distinctive and fixed in the accepted record. It is never extracted during a run. The server port is documented at `README.md:36,56`. The probe establishes successful server-side page rendering, with no claim about every route, browser assets or database operation.

Allow 120 seconds of polling for cold JVM startup on the shared machine. ESZ's registry readiness allowance is 30 seconds. HTTP operations use a 5-second socket timeout and the loop checks elapsed time between attempts, so an in-flight call can extend the poll budget. Pull and container startup are separate (`ci/esz/check.py:886–894,1004–1016,1154–1220`). The first run must establish actual platform, HTTP content and startup cost.

Next action: Inventory the same manifest after the smoke attempt.

## Security evidence

**petclinic SBOM** — Advisory by owner (`choices.md:23`). Command E (`ci/verify:34`) uses the ESZ security reference's digest-pinned Syft container, sharing the disposable registry's network namespace. The tool reads the final runnable manifest over local HTTP, without a Docker socket mount or registry login. It produces one SPDX 2 JSON file at `ci-out/reports/petclinic.spdx.json`. The four-minute limit plus 30 seconds grace bounds the advisory inventory on a cold machine.

```sh
test -n "$ESZ_IMAGE_DIGEST" && timeout -k 30s 4m docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/petclinic@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/petclinic.spdx.json
```

The helper sequence at `ci/verify:29–34` resolves the digest before smoke and inventory. The digest guard prevents lookup with an empty subject. ESZ compares the sole document subject to the runnable digest (`ci/esz/check.py:773–881`). A tag, source SBOM, build-stage inventory or Maven CycloneDX output cannot satisfy it. Missing or mismatched evidence is advisory. Syft availability on arm64 and the actual document subject remain unverified.

**Scans and delivery.** The image vulnerability scan is off, with no producer. “We do not want a scan in this pipeline.” No separate secret scanner is proposed. No release job, external image push, deploy, signing or service-issued provenance is provided. The workflow uses read-only repository permissions and disables checkout credential persistence (`.github/workflows/esz-ci.yml:14–26`). No user-supplied secret is required. GitHub handles checkout and artifact transport with its own job facilities. The card, logs, XML and SBOM can be uploaded to Actions as evidence. The image stays local to the run. ESZ removes its smoke container, registry including its volume and local run references during normal cleanup (`ci/esz/check.py:1199–1220`).

Production readiness is unproven. For example, `R/application.properties:18–21` exposes all actuator endpoints for development. Run the trial under a disposable account without accessible registry or release credentials, keys or other secrets. The build has the rights of that account and the Docker daemon. Redirecting home directories alone cannot isolate it.

Next action: Review the proposed files and unresolved runtime assumptions.

## The change

All paths below are relative to `OUT/tree` and mirror the repository. `OUT/change.diff` contains all twelve paths. The proposal and diff stay outside the repository.

| Path | Purpose |
| --- | --- |
| `.esz/project.json` | Owner requirements, versions, prerequisites, exact producers, modes, image probe and exclusions. |
| `ci/verify` | Executable POSIX entry point (0755) with five recorded producers, image sequence and verdict. |
| `.github/workflows/esz-ci.yml` | Generated Actions entry point, Java and Python setup, summary and artifact retention. |
| `ci/esz/LICENSE` | Original Apache license for the copied assets. |
| `ci/esz/accepted.schema.json` | Acceptance baseline structure. |
| `ci/esz/check.py` | Validation, baseline comparison, report and image evidence, result and card. |
| `ci/esz/github-actions.yml.tmpl` | Source of the rendered workflow. |
| `ci/esz/lib.sh` | Step recording, registry and smoke orchestration, final verdict. |
| `ci/esz/project.schema.json` | Strict project record definition. |
| `ci/esz/result.schema.json` | Machine-readable result definition. |
| `ci/esz/trigger.py` | Reproducible workflow renderer. |
| `src/checkstyle/nohttp-checkstyle-suppressions.xml` | Only existing file changed. Suppress NoHTTP for the two named vendored files using a path-boundary and end-anchored expression supporting both path separators. |

**Effect on existing checks.** Maven scans the whole root at validate (`pom.xml:198–213`). Gradle's checkstyleNohttp scans the same tree with shared configuration (`build.gradle:85–117`). The filter reads the shared suppression file (`src/checkstyle/nohttp-checkstyle.xml:5–9`). The original exceptions at lines 6–11 omit the new assets. Only `ci/esz/check.py:1011,1065,1181,1572` and `ci/esz/LICENSE:4,196` contain plain HTTP strings, for local registry/probe URLs and the original license. The proposal keeps the files verbatim and scopes the exception to NoHTTP on these two filenames. No exemption covers the rest of ci, ci-out, the workflow, owner record or application. Logs generated under ci-out may themselves be inspected on subsequent Maven phases. Check that behavior on the first run.

The Java formatter has no new Java source to process. The translation test restricts its search to src/main (`T/system/I18nPropertiesSyncTest.java:39–47`). No existing build, dependency or workflow command changes. Existing Maven and Gradle workflows may still block on formatting and run alongside ESZ. The project checks are unverified.

## Gaps

- The renderer explicitly reports **docker-compose** and **timeout**. The workflow does not install either. A working Docker Compose v2 plugin available via `docker compose` and GNU coreutils `timeout` must already be on the runner. Git and Docker are runner-provided. Python 3.12 is an implementation choice above ESZ's minimum of 3.9 (`ci/esz/check.py:3`). No separate database installation is assumed.
- The rendered runner is `ubuntu-latest`, with a fixed 60-minute job timeout (`.github/workflows/esz-ci.yml:18–20`). It does not specify arm64, four CPUs or 8 GB. Use a separate Linux arm64 disposable environment matching the owner's first trial. The named step limits are individual budgets. Image operations, setup and shutdown also consume wall time, so the job can expire first.
- Tag and off-main PR jobs can start setup despite the body guard. Their early exit creates no card and establishes no verification. Removing the event subscriptions themselves would require changing the upstream template. The extra workflow does not configure branch protection.
- Confirm anonymous Maven and registry access, wrapper download, compatible arm64 images, free port 5432, memory headroom, actual test counts and cleanup, inherited plugin behavior, smoke response and SBOM identity. An interrupted job can leave daemon resources. An advisory inventory failure cannot rescue or invalidate a mandatory result.
- Use a fresh clone of the accepted commit. Git cleanliness checks cannot account for every ignored file or hostile build action. The supplied repository was inspected from a separate working directory. For unfamiliar repositories, use a fresh clone as data from a separate directory. A prompt alone cannot guarantee isolation.
- Static checks only. The ESZ 0.1.8 files matched their originals, `check.py validate` succeeded and `trigger.py --check` reproduced the staged workflow. No project build, plugin, test, container, scan, baseline write or acceptance has run.

## To accept

A yes authorizes copying only the twelve reviewed paths above to the same repository locations, preserving the executable mode and checking for unexpected changes first. Then, from the repository root, write `.esz/accepted.json` with the following command.

```sh
python3 -I ci/esz/check.py accept \
  --input pom.xml \
  --input mvnw \
  --input .mvn/wrapper/maven-wrapper.properties \
  --input src/checkstyle/nohttp-checkstyle.xml \
  --input src/checkstyle/nohttp-checkstyle-suppressions.xml \
  --input docker-compose.yml \
  --input src/main/resources/application.properties \
  --input src/main/resources/application-mysql.properties \
  --input src/main/resources/application-postgres.properties \
  --input src/main/resources/db/h2/schema.sql \
  --input src/main/resources/db/h2/data.sql \
  --input src/main/resources/db/mysql/schema.sql \
  --input src/main/resources/db/mysql/data.sql \
  --input src/main/resources/db/postgres/schema.sql \
  --input src/main/resources/db/postgres/data.sql \
  --input src/test/java/org/springframework/samples/petclinic/MySqlIntegrationTests.java \
  --input src/test/java/org/springframework/samples/petclinic/PostgresIntegrationTests.java \
  --input src/main/java/org/springframework/samples/petclinic/system/WelcomeController.java \
  --input src/main/resources/templates/welcome.html \
  --input src/main/resources/templates/fragments/layout.html \
  --input src/main/resources/messages/messages.properties \
  --input src/main/resources/messages/messages_en.properties
```

These inputs cover the build manifest, wrapper, both NoHTTP files, Compose, the three profiles and their startup SQL, database test wiring and the welcome page's routing, templates and English message fallback. The record, executable, workflow and all eight helper files are included automatically (`ci/esz/check.py:1957–1978`). There is no generated Dockerfile or ignore file. The baseline records drift for review. It does not replace execution evidence.

Acceptance does not commit, push or run the project. A trial requires a separate request and a disposable checkout of the accepted commit with no reachable release or registry credentials. Its review starts with `ci-out/CARD.md` and `ci-out/result.json`.

