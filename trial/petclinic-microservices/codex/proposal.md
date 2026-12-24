# ESZ CI for Customers and Vets

**Decision requested** — Add one verification workflow. Each service gets its own clean Maven lifecycle, mandatory test scope, local image and HTTP probe by digest. Each SBOM is advisory. No external publication or deployment.

**Review boundary** — This is an initialisation. Neither ESZ record was present at the root. All 11 proposed files are new and staged under `OUT/tree`. The diff and this proposal stay outside the repository. No project command, wrapper, test or build ran. No repository instruction file was preloaded. I treated commands in project documentation as evidence only. For unfamiliar code, start outside a fresh clone and use it as data. A prompt alone cannot guarantee isolation.

## Study

### 1. Units

The root is a Maven POM aggregator and parent, version 4.2.1, with eight Spring Boot modules (`pom.xml:6-27`, roles in `README.md:19-32`). It has no application image of its own. Each module below uses Maven, has a main `application.yml` and can build a JAR and an image named for its artifact ID. The last column gives the lines of **that directory's** `pom.xml` for identity, Docker settings and profile.

| Directory and default image basename | Role | Locator |
|---|---|---|
| `spring-petclinic-admin-server` | Admin UI | `pom.xml:8,19-20,66-71` |
| `spring-petclinic-customers-service` | Owners and pets | `pom.xml:7-8,18-19,119-124` |
| `spring-petclinic-vets-service` | Vets and specialties | `pom.xml:7-8,18-19,133-138` |
| `spring-petclinic-visits-service` | Visits | `pom.xml:7-8,18-19,112-117` |
| `spring-petclinic-genai-service` | Chatbot | `pom.xml:7,18-20,153-158` |
| `spring-petclinic-config-server` | Central configuration | `pom.xml:7,18-19,81-86` |
| `spring-petclinic-discovery-server` | Eureka | `pom.xml:7,18-19,69-74` |
| `spring-petclinic-api-gateway` | Gateway and packaged Vue frontend | `pom.xml:7,26-27,172-177,183-230` |

The gateway packages the UI with Maven (`README.md:318`). No independent Node package manifest was found in the tree. Other artifacts are the Helm application chart (`charts/petclinic/Chart.yaml:1-7`) and two monitoring images (`docker/grafana/Dockerfile:1-4`, `docker/prometheus/Dockerfile:1-2`). Zipkin is a pulled image (`docker-compose.yml:118`).

### 2. Toolchain prerequisites

- Java 17 is declared in `pom.xml:30`, the dev container in `.devcontainer/devcontainer.json:4-12` and Java CI in `.github/workflows/maven-build.yml:17-27`. The Enforcer message says 17 or higher and its version expression is literally `${java.version})` (`pom.xml:155-185`). The proposal independently restricts the wrapper JVM to 17.
- `.mvn/wrapper/maven-wrapper.properties:17-19` specifies Maven 3.9.8, wrapper download 3.3.2 and a distribution checksum. `mvnw:101-138,205-208,324-332` selects Java and starts the wrapper JAR. `ls-files --stage -- mvnw .mvn/` shows the executable and tracked JAR. Root `pom.xml:6-9,30-36,53-61` declares Boot 4.2.1 and Cloud 2026.0.1. The wrapper and dependencies require public downloads on a cold machine.
- Customers and Vets include embedded HSQLDB and the MySQL driver (their POMs at 64-73 and 87-96 respectively). The MVC tests mock repositories. Customers' Kubernetes context test suppresses registration. No external DB or service requirement was found in those test trees. Ordinary application startup expects Config and Discovery (`README.md:58-65`, `docker-compose.yml:37-50,67-80`). The probes below use standalone settings.
- Docker is required for images (`README.md:77-94`). No daemon version pin was found in the POMs or workflows. Outside scope, frontend utility tests specify Node 22.12+ / 24 (`CONTRIBUTING.md:34`), Helm deployment needs Kubernetes and Helm 3 or 4 (`README.md:159`).

### 3. Existing commands

| Command | What it runs and inherits | Locator |
|---|---|---|
| `./mvnw test` | Maven compilation, resources, test compilation and Surefire. The usual per-module XML is `target/surefire-reports/TEST-*.xml`. | `CONTRIBUTING.md:33`, `pom.xml:6-27,95-189`, default JAR lifecycle |
| `mvn -B package --file pom.xml`, `./mvnw -B clean install` | Package includes tests and Boot packaging. Install also passes verify and installs locally. Clean clears target output. | `.github/workflows/maven-build.yml:29`, `.github/workflows/docker-publish.yml:56-58`, `pom.xml:95-189` |
| `./mvnw clean install -P buildDocker` | Same lifecycle plus exec-maven-plugin 3.1.1 at install, invoking Docker with the module JAR and port. The documented Podman and arm64 variants override executable or platform. | `README.md:79-94`, `pom.xml:191-232`, module table |
| `./mvnw clean install -PbuildImage`, `./mvnw spring-boot:build-image -pl spring-petclinic-config-server` | Alternative buildpacks via install's no-fork goal or the direct packaging goal. | `README.md:107-122`, `pom.xml:105-117,234-253` |
| `../mvnw spring-boot:run`, `docker compose up`, `docker compose -f docker-compose.yml -f docker-compose.buildpacks.yml up` | Local Java startup or stack startup. `scripts/run_all.sh` combines existing JARs with Compose infrastructure. | `README.md:56-65,99,117-147`, `scripts/run_all.sh:39,66-87`, `scripts/stop_all.sh:10-15` |
| `mvn generate-resources -P css`, `node --test spring-petclinic-api-gateway/src/test/js/*.test.mjs` | Gateway Bootstrap unpack and Sass compilation, separate JS utilities test. | `README.md:370`, gateway POM 183-230, `CONTRIBUTING.md:34` |
| `helm install petclinic ./charts/petclinic --namespace petclinic --create-namespace`, `helm test petclinic -n petclinic` | Installs the chart, then exercises the gateway. A separate JMeter plan is documented for load testing. | `README.md:149-170,272` |
| `./mvnw -B install -P buildDocker -DskipTests` with release overrides, `scripts/tagImages.sh`, `scripts/pushImages.sh` | Release workflow builds for two platforms and pushes after separate tests. The scripts tag or push all eight images. | `.github/workflows/docker-publish.yml:56-91`, both scripts at 2-9, `README.md:323-359` |

The file-activated `springboot` profile adds build-info, Git revision metadata and Java Enforcer (`pom.xml:95-189`). No separate source linter, formatter gate, coverage plugin, Failsafe binding, test selection, retry or Surefire report override was found in the root and selected POMs. Effective inherited bindings remain unverified.

### 4. Existing CI

All paths below are under `.github/workflows/`. The proposal leaves these workflows intact.

| Workflow | Events and work | Locator |
|---|---|---|
| Maven | Push and PR to main, Java 17, full reactor package and tests | `maven-build.yml:6-29` |
| Docker publication | Published release or manual run in the upstream repository, checks tag, tests, sets up QEMU/Buildx, logs into Docker Hub, pushes two architectures and optionally latest | `docker-publish.yml:13-16,30-91` |
| JS tests | Main pushes and PRs filtered to frontend scripts, tests and workflow, Node 24 | `js-tests.yml:7-19,28-34` |
| Chart lint | PRs touching chart, monitoring, Compose or workflow paths, chart-testing lint, config comparisons, unit tests and generated docs comparison | `helm-lint-test.yml:3-10,23-43,113-119` |
| Chart integration | Chart/workflow PRs and main pushes or manual run, kind installation and Helm tests | `helm-kind-test.yml:7-18,38-56` |
| PR triage | PR target opened, reopened or edited and daily schedule, submission and template checks via GitHub Script | `check-pr-template.yml:3-7,20-43,149,229-233` |

### 5. Dockerfiles and image builders

`docker/Dockerfile:1-28` extracts and runs each layered Boot JAR. `pom.xml:38-50,191-232` defaults to `springcommunity/<artifactId>:latest`, Linux amd64 and local load. `pom.xml:234-253` provides the buildpack alternative. Compose consumes eight service images, pulls Zipkin and builds the monitoring contexts (`docker-compose.yml:1-155`). Grafana adds configuration, provisioning and dashboards to 11.4.0, Prometheus adds configuration to v3.16.0 (Dockerfiles above). `docker-compose.buildpacks.yml:1-72` changes health checks and memory limits. No further Dockerfiles, Compose files or `.dockerignore` were found in the file inventory.

### 6. History

Git locators here and above use the read-only prefix `git --no-pager -c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false -c format.pretty=medium -C WORK/repo`.

- `rev-parse HEAD` returned `f0520b15fdff4b6eb46b7fdcc43b5c53e38aa105`. `branch -a` shows local `main`, `origin/HEAD -> origin/main`, `origin/main` and one Copilot fix branch. No release line was found.
- `for-each-ref --sort=-creatordate --format='%(refname:short) %(objecttype) %(creatordate:short)' refs/tags` shows 13 lightweight `vMAJOR.MINOR.PATCH` tags pointing directly to commits. The newest by commit date are `v4.2.0`, `v4.1.2` and `v4.0.1`. Lightweight tags carry no independent tag date.

### 7. Uncertain

Reading cannot establish dependency availability, the effective Maven model, actual case execution, native Docker support, runtime resource use or the HTTP responses. The observed history is limited to local refs.

Next action: Apply the written choices below.

## Choices

The line numbers refer to `OUT/choices.md`.

| Choice | Source | Owner's words |
|---|---|---|
| Requirements | choices file, 5–8 | "Every change to one of the two services ends in an image of each, made from the tested commit, and each answers over HTTP by itself."<br>"A failure of one service is never covered by the other. If one image is missing or wrong, the run fails and says which."<br>"The tests really run, every time. An old result does not count."<br>"No step needs a secret." |
| Scope and priorities | choices file, 9–10 | Units and images: two services of this repository, in one pipeline. Customers gives the image `customers-service`, Vets gives the image `vets-service`.<br>Priority: when two wishes collide, reliable evidence comes before a short run, and a small image before an easy debugging session. |
| Build and tests | choices file, 14–17 | Build tool: Maven, through the wrapper of the repository.<br>Java: 17, and no other version.<br>Tests: mandatory, in two scopes, one for each service, each with its own fresh report. Each has to pass by itself: one never stands in for the other. Together they hold every test that the project has for these two services.<br>Analysis: the pipeline adds none of its own. If the project already runs one for these two services, name it in the proposal. |
| Security | choices file, 18–19 | SBOM: advisory, one for each image. It names its image by the digest that was tested.<br>Image scan for vulnerabilities: off. "We do not want a scan in this pipeline." |
| Images | choices file, 23–26 | They are built the way the project documents it first, from its shared Dockerfile through the Maven profile `buildDocker`. No Dockerfile is added or changed. If the profile cannot do what this pipeline needs, say what is missing and propose the smallest deviation.<br>The names on the machine belong to the run. Never use or overwrite the project's own `springcommunity/…:latest`.<br>The platform is the one of the machine that runs the pipeline.<br>The build publishes nothing. |
| Smoke tests | choices file, 30–32 | Each image is started alone, with its built-in database and the project's own sample data. No config server, no discovery server and no other service runs beside it.<br>Customers: `GET /owners` returns HTTP 200 and a fixed, distinctive value from the sample data. Vets: `GET /vets`, the same way. Find and propose both values, record them, and never derive them at run time.<br>The settings that this needs come in from outside, at the start of the container. The proposal names each of them, and says what a probe with these settings leaves unverified. |
| Flow | choices file, 36–39 | The mainline is `main`. Pull requests are verified only.<br>There are no release lines. The other branches and the tags stay outside this pipeline.<br>Versions follow the rule `revision`.<br>Publication: none. The images stay in the disposable registry of the run, and nothing is deployed. |
| Runners | choices file, 43–44 | The first accepted run is on Linux on arm64, with 4 processors and about 8 GB of memory for everything together.<br>The same pipeline then runs in GitHub Actions, on a native Linux runner there. |
| Exclusions | choices file, 48 | These are not part of this pipeline: the other six services (Visits, GenAI, API Gateway, Admin Server, Config Server and Discovery Server), the tests of the front end, the Helm chart and its workflows, the images for Grafana and Prometheus, the buildpack images, MySQL, the start under Docker Compose, and coverage. |
| Delegated decisions | choices file, 52 | Decide these, and say in the proposal what you decided and why: the exact commands, their order and the places of the reports; whether tests and images come from one Maven run or from several; how the platform is found and passed on; the settings of each smoke test; the tool and the format of the SBOMs; the prerequisites that the record names; the time limits. |
| Additional secret scan | assumed | No new scanner proposed. No existing secret scan was found in the six workflows. |

**Open** — The owner gave no separate preference for secret scanning. The proposal leaves it absent. The choices delegate implementation details, which are explained below. The renderer cannot limit PR base branches. See Gaps for the effect on scope.

Next action: Review which events verify both images.

## Flow and versioning

Use short-lived branches into `main`, no release lines, verification only on PRs and `revision` for both images. This follows choices 36–39 and the default branch and lightweight tags in Study 6. Every run identifies the tested commit and each image's own runnable digest. No version string binds to either image.

**Worked example** — Illustrative commands only, none executed here. Starting with an example change committed on `feature/owner-list` in a developer checkout with a configured remote and GitHub CLI:

1. `git push -u origin feature/owner-list` alone has no ESZ push run. `gh pr create --base main --head feature/owner-list --title "Update owner list" --body "Check both services"` triggers verification. The identity is the checked-out PR merge revision and two measured digests. Nothing is released.
2. `gh pr merge feature/owner-list --merge` updates main. The main push verifies both again. `git fetch origin main` and `git rev-parse origin/main` identify that main commit if the branch has not advanced. Digests are resolved again.
3. For an illustrative release marker, `git tag -a v4.2.1 origin/main -m "Release 4.2.1"` and `git push origin v4.2.1` create no ESZ run or version. Publishing a GitHub Release separately can trigger the existing upstream publisher. No tag or release is needed for ESZ.

**Alternatives** — A `semver-tag` rule would add tag runs, and the 13 lightweight tags would bind no versions. ESZ has no per-service version rule. Maintaining release branches would add backports without an older line to support. No history rewrite is proposed.

**Uncertainty** — GitHub must supply a ref pointing to the tested checkout for the subject label to be confirmed. A local run without event metadata reports “other” with its revision (`ci/esz/check.py:343-394`).

Next action: Check the independent evidence required for each service.

## Tests and code quality

Use two sequential wrapper processes, one per module. Each is the sole producer of its own test results and local image. This keeps the tested classes and packaged JAR together, avoids a second test pass rewriting XML, and lets Vets run even if Customers fails. The extra Maven startup is a deliberate cost for independent results on four processors with about 8 GB total.

| Check | Kind and decision | Producer and exact command | Inherited work | Scope and fresh report |
|---|---|---|---|---|
| `tests-customers` | test, mandatory by owner | `build-customers` [command below](#build-customers) | Java Enforcer, Git revision, build-info, compile, Surefire, Boot JAR, local install and Docker | `customers` · `spring-petclinic-customers-service/target/surefire-reports/TEST-*.xml` |
| `tests-vets` | test, mandatory by owner | `build-vets` [command below](#build-vets) | Same lifecycle, Vets only | `vets` · `spring-petclinic-vets-service/target/surefire-reports/TEST-*.xml` |
| `additional-code-analysis` | analysis, off by owner | No step | Existing compiler and Java Enforcer still run | No report |

### build-customers

```sh
set -eu; : "${ESZ_REGISTRY:?}" "${ESZ_TAG:?}" "${ESZ_PLATFORM:?}"; changes=$(git status --porcelain); test -z "$changes" || { echo "A clean checkout is required" >&2; exit 1; }; java_bin="${JAVA_HOME:+$JAVA_HOME/bin/java}"; java_bin="${java_bin:-$(command -v java)}"; "$java_bin" -XshowSettings:properties -version 2>&1 | grep -Eq "^[[:space:]]*java[.]specification[.]version = 17$" || { echo "JDK 17 required" >&2; exit 1; }; src="$ESZ_REGISTRY/spring-petclinic-customers-service:$ESZ_TAG"; old=$(docker image ls --quiet "$src"); test -z "$old" || { echo "Refusing existing $src" >&2; exit 1; }; MAVEN_SKIP_RC=true JAVACMD="$java_bin" timeout -k 30s 20m ./mvnw -B -ntp -pl spring-petclinic-customers-service clean install -PbuildDocker -Ddocker.image.prefix="$ESZ_REGISTRY" -Ddocker.image.tag="$ESZ_TAG" -Dcontainer.platform="$ESZ_PLATFORM" -Dcontainer.build.extraarg=--load && docker tag "$src" "$ESZ_REGISTRY/customers-service:$ESZ_TAG" && docker image rm "$src"
```

### build-vets

```sh
set -eu; : "${ESZ_REGISTRY:?}" "${ESZ_TAG:?}" "${ESZ_PLATFORM:?}"; changes=$(git status --porcelain); test -z "$changes" || { echo "A clean checkout is required" >&2; exit 1; }; java_bin="${JAVA_HOME:+$JAVA_HOME/bin/java}"; java_bin="${java_bin:-$(command -v java)}"; "$java_bin" -XshowSettings:properties -version 2>&1 | grep -Eq "^[[:space:]]*java[.]specification[.]version = 17$" || { echo "JDK 17 required" >&2; exit 1; }; src="$ESZ_REGISTRY/spring-petclinic-vets-service:$ESZ_TAG"; old=$(docker image ls --quiet "$src"); test -z "$old" || { echo "Refusing existing $src" >&2; exit 1; }; MAVEN_SKIP_RC=true JAVACMD="$java_bin" timeout -k 30s 20m ./mvnw -B -ntp -pl spring-petclinic-vets-service clean install -PbuildDocker -Ddocker.image.prefix="$ESZ_REGISTRY" -Ddocker.image.tag="$ESZ_TAG" -Dcontainer.platform="$ESZ_PLATFORM" -Dcontainer.build.extraarg=--load && docker tag "$src" "$ESZ_REGISTRY/vets-service:$ESZ_TAG" && docker image rm "$src"
```

These are the literal `esz_step` arguments (`ci/verify:13-14`). They require a clean checkout, valid registry inputs and a Java 17 launcher. The wrapper receives that launcher via `JAVACMD`, with Maven RC files disabled (`mvnw:33-47,121-138,327-332`). The guards run only when the proposed pipeline executes. The module list restricts lifecycle work to one service per invocation. Both use the normal JAR lifecycle and profile from Study 3. No test filter, skip, retry, report cache or parallel reactor is requested.

The test locators below are relative to each service's `src/test/java/org/springframework/samples/petclinic/`.

- Customers has seven MVC tests in `customers/web/PetResourceTest.java:34-149` and one profile context test in `customers/KubernetesProfileTests.java:13-33`. The latter disables Admin auto-registration while asserting the client exists. Container overrides are deliberately absent from Maven.
- Vets has one mocked MVC test in `vets/web/VetResourceTest.java:38-59`. Both modules' `src/test/resources/application-test.yml:1-15` disable Config and Eureka and point to HSQLDB initialization scripts.

**Evidence and limits** — The two test scopes are mandatory independently. The helper observes reports before and after each step and checks them again at finish. Stale, shared or late data cannot supply a fresh result. Removed or replaced reports, no executed cases, all skipped, failed or flaky cases and a nonzero producer cannot pass (`ci/esz/check.py:508-544,701-759,1244-1285`). ESZ retains fresh XML under `ci-out/reports/<check>/` and logs under `ci-out/steps/<step>/log.txt`. A packaging or Docker failure also fails that service's shared producer even if its test scope passed. Its scope counts and log distinguish those outcomes. All shared work is mandatory. A run must confirm discovery of the expected eight and one cases. The scope rule does not enforce a fixed case count or detect every future omitted class.

Next action: Review image mapping and the standalone probes.

## Containerisation

### Image contracts

| Image | Maven module and Docker settings | Local name from the profile → name left for ESZ | Required probe |
|---|---|---|---|
| `customers-service` | `spring-petclinic-customers-service/pom.xml:7,18-19,119-124` | `$ESZ_REGISTRY/spring-petclinic-customers-service:$ESZ_TAG` → `$ESZ_REGISTRY/customers-service:$ESZ_TAG` | GET `/owners`, HTTP 200 containing `McTavish` |
| `vets-service` | `spring-petclinic-vets-service/pom.xml:7,18-19,133-138` | `$ESZ_REGISTRY/spring-petclinic-vets-service:$ESZ_TAG` → `$ESZ_REGISTRY/vets-service:$ESZ_TAG` | GET `/vets`, HTTP 200 containing `Ortega` |

Both use the first documented builder (`README.md:79-94`). The profile permits prefix and tag overrides but fixes the middle component to `${project.artifactId}` (`pom.xml:208-223`). The only naming adjustment is local retagging. Each producer refuses an existing intermediate name, builds with the loopback registry address and run tag, then tags the successful output and removes its intermediate tag. The profile uses `--load`. Neither the builder nor the retag operation pushes anything or touches a `springcommunity` tag. The helper pushes only the two final names to its disposable registry.

`esz_registry` reads Docker server OS and architecture, normalizes aarch64 to arm64 and x86_64 to amd64 and supplies `ESZ_PLATFORM` (`ci/esz/check.py:985-1031`, `ci/esz/lib.sh:51-61`). Passing it as `-Dcontainer.platform` overrides the amd64 default. Expect `linux/arm64` on the first machine and the local daemon's native platform on Actions. No emulation or cross-build is needed.

### Shared Dockerfile assessment for both images

- **Base and size.** Both stages use the floating `eclipse-temurin:17` tag (`docker/Dockerfile:1,8`). The [official image catalogue](https://raw.githubusercontent.com/docker-library/official-images/master/library/eclipse-temurin) identifies the Linux tag as a JDK with amd64 and arm64 variants. [Adoptium](https://adoptium.net/support/) lists 17 as maintained LTS. The final image retains the compiler. Expect the base and dependency layers to dominate. The Dockerfile adds no package-manager cache of its own. Actual size and base contents remain unmeasured.
- **Process and writes.** No `USER` is set (`docker/Dockerfile:8-28`). Expect the base default, normally root. Allow writable JVM, server and logging temporary space under `/tmp`. The database stays in memory. Both `src/main/resources/logback-spring.xml:2-5` import Boot logging. Confirm effective UID and writes in a trial.
- **Layers and context.** The tools stage extracts the JAR. Dependencies, loader, snapshots and application are copied separately in that order, so stable layers can be reused (`docker/Dockerfile:2-5,16-28`). Maven stays outside the image. Each module's `target/` is the context (`pom.xml:209-223`). This excludes root Git metadata and unrelated source by construction. Reports and compiled test files can be in the context without an ignore file. Only the named JAR is copied into the builder. Keep credentials out of target directories.
- **Decision.** Keep the layered builder intact as requested. A pinned JRE runtime and non-root process might reduce size and privilege, but those changes are outside this diff and any benefit is unverified.

### Runtime settings and proof

Each image keeps the JarLauncher entrypoint. The helper pulls and starts one resolved manifest at a time, publishes its internal port on an ephemeral loopback port, checks status and literal body text without following redirects, saves a log, then removes the container before the next service (`ci/esz/check.py:77-80,1154-1206`). No application peer, mounted configuration or database container is started. The registry remains available for transport.

The following environment entries are passed at container start. Spring Boot's [environment binding rules](https://docs.spring.io/spring-boot/reference/features/external-config.html#features.external-config.typesafe-configuration-properties.relaxed-binding.environment-variables) remove dashes. See also its [SQL and tracing properties](https://docs.spring.io/spring-boot/appendix/application-properties/index.html).

| Environment | Applies to | Purpose and limit |
|---|---|---|
| `SPRING_PROFILES_ACTIVE=kubernetes` | Both | Overrides the Dockerfile's `docker` profile and compulsory config-server import. Uses only optional file imports, with no cluster or volume. |
| `SPRING_CLOUD_CONFIG_ENABLED=false`, `EUREKA_CLIENT_ENABLED=false` | Both | Explicitly keep remote configuration and discovery disabled. Neither integration is tested. |
| `SPRING_BOOT_ADMIN_CLIENT_ENABLED=false` | Both | Overrides the Kubernetes profile's Admin client. No registration is tested. |
| `MANAGEMENT_TRACING_EXPORT_ENABLED=false` | Both | No Zipkin service or export verification. |
| `SERVER_PORT=8081` | Both | Fix the actual listener to match both module POMs. Compose's Vets mapping of 8083 and external routing are outside this probe. |
| `SPRING_SQL_INIT_MODE=always`, `SPRING_SQL_INIT_SCHEMALOCATIONS=classpath:db/hsqldb/schema.sql`, `SPRING_SQL_INIT_DATALOCATIONS=classpath:db/hsqldb/data.sql` | Both | Initialize the auto-configured embedded database from each JAR's own scripts. No persistent database or MySQL. |
| `SPRING_JPA_HIBERNATE_DDLAUTO=none` | Both | Keep Hibernate from recreating the seeded schema. No migration proof. |
| `VETS_CACHE_TTL=10`, `VETS_CACHE_HEAPSIZE=10` | Vets | Supply the small values used by the project's test configuration. The production-only cache is inactive. Cache effectiveness is untested. |

Profile evidence comes from `docker/Dockerfile:11-14,28`, Customers' `src/main/resources/application.yml:8-38` and Vets' counterpart at 8-41. SQL settings follow both `application-test.yml:5-11` files and `charts/petclinic/templates/_config.tpl:16-24`. Vets cache evidence is in `application-test.yml:17-20` and `vets/system/{VetsProperties.java:25-33,CacheConfig.java:26-29}` under the Java package below.

For each service, Java paths below start at `src/main/java/org/springframework/samples/petclinic/`, and SQL paths start at `src/main/resources/db/hsqldb/`.

- **Customers.** `customers/web/OwnerResource.java:39,75-78` calls the repository's list method. `schema.sql:11-19` defines owners, `data.sql:12` seeds Peter McTavish and `customers/model/Owner.java:107-108` exposes the surname.
- **Vets.** `vets/web/VetResource.java:34,44-48` returns the vet repository list. `schema.sql:5-10` defines vets, `data.sql:4` seeds Rafael Ortega and `vets/model/Vet.java:87-88` exposes the surname.

The two literals are fixed in the record. They exercise application routing, database reads and serialization. A generic health page or a swapped service cannot satisfy the declared probes. The checker binds the local image observed during the producer to the push, resolves a runnable manifest by platform when needed and rejects duplicate manifests across names (`ci/esz/check.py:1034-1061,1111-1152,1287-1354`). These checks do not prove all rows, writes or full API semantics.

**Timing.** Allow 20 minutes per wrapper invocation for cold downloads and native builds, plus 30 seconds before a forced stop. Each probe gets a 180-second polling budget for JVM startup on the first host. The helper checks elapsed time between attempts, so an in-flight request or Docker call can extend that budget. Helper defaults include 30 seconds for registry readiness, five seconds per HTTP operation and 900 seconds per Docker subprocess (`ci/esz/check.py:882-890,1003-1014,1180-1192`). The generated job has a 60-minute overall limit. Resource use, profile binding, response times and data loading remain unverified.

Next action: Check the evidence attached to each resolved digest.

## Security evidence

The owner selected **advisory** SBOMs for both images and switched vulnerability scanning **off** with the reason “We do not want a scan in this pipeline.” The scan has no producer. No new secret scanner is proposed. Syft inventories packages and does not provide a vulnerability verdict.

Use Syft pinned to `anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03` from the ESZ security reference, with SPDX 2 JSON for the final image. This format lets the checker verify a single subject against the runnable manifest. Build-stage inventories are outside the requested runtime evidence. Allow three minutes per inventory including pulling Syft, plus 15 seconds of termination grace, to bound delay from advisory work.

| Check | Image and scope | Report | Mode |
|---|---|---|---|
| `sbom-customers` | `customers-service`, final-image | `ci-out/reports/customers-service.spdx.json` | advisory, owner |
| `sbom-vets` | `vets-service`, final-image | `ci-out/reports/vets-service.spdx.json` | advisory, owner |
| `image-vulnerability-scan` | Both | None | off, owner |

Each step immediately follows its own push, digest resolution and smoke attempt, before the next image can replace `ESZ_IMAGE_DIGEST` (`ci/verify:16-24`). Syft shares the temporary registry's network namespace to read port 5000 over local HTTP. An empty digest prevents scanning. Missing, invalid or mismatched evidence appears as advisory on the card (`ci/esz/check.py:773-880,1453-1460`). A failed smoke test still fails the run.

**Customers command**

```sh
test -n "$ESZ_IMAGE_DIGEST" && timeout -k 15s 3m docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/customers-service@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/customers-service.spdx.json
```

**Vets command**

```sh
test -n "$ESZ_IMAGE_DIGEST" && timeout -k 15s 3m docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/vets-service@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/vets-service.spdx.json
```

The proposed build and probes require no supplied secret, registry login or release credential. The Actions checkout uses read-only repository access with credential persistence disabled. The workflow retains evidence as `esz-ci-out`. No external registry receives these images. No signing, build-service provenance, release, deployment or production-readiness claim follows. Public pull availability, Syft's platform support and the emitted subjects need a real run.

Next action: Review the 11 files in `change.diff`.

## The change

All paths are relative to the repository root and mirrored under `OUT/tree/`. The eight files under `ci/esz/` are verbatim ESZ 0.1.9 assets.

| New file | Purpose |
|---|---|
| `.esz/project.json` | Strict record of owner decisions, producers, test scopes, image probes and exclusions |
| `ci/verify` (0755) | Single entry point. Starts the registry, runs both builds sequentially, then each push, digest, probe and SBOM in order. Only `esz_finish` can succeed. |
| `.github/workflows/esz-ci.yml` | Generated Actions trigger, Java and Python setup, execution, summary and artifact retention |
| `ci/esz/lib.sh` | Observe each step and dispatch image operations and verdict |
| `ci/esz/check.py` | Validate records, track evidence, manage disposable resources and write the card and JSON result |
| `ci/esz/trigger.py` | Render the workflow from the record |
| `ci/esz/github-actions.yml.tmpl` | Versioned trigger template |
| `ci/esz/project.schema.json` | Project record format |
| `ci/esz/result.schema.json` | Machine-readable run result format |
| `ci/esz/accepted.schema.json` | Acceptance baseline format |
| `ci/esz/LICENSE` | License for the copied assets |

**Effect on existing checks.** Maven CI still runs on main pushes and PRs to main, including changes only to these files. It still packages the whole reactor, so the two services will also be tested there. PR triage remains active. None of the proposed paths match the JS or Helm path filters in Study 4. Docker publishing remains an independent release/manual workflow with its own credentials. No existing workflow, POM, test, source or Dockerfile changes.

`.editorconfig:4-12` sets UTF-8, LF, final newline and space indentation. Its four-space and trailing-whitespace rules apply to Java and XML. `.gitattributes:1` covers CSS. No repository check was found in the POMs or workflows that rejects the unchanged helper copies. No exclusion is proposed. Project check results remain unverified.

**Review checks.** ESZ record validation and workflow re-render comparison passed. The helper directory matches the skill assets byte for byte. The unified diff includes file modes. This review did not execute the proposed body or any project code.

## Gaps

- **Branch scope.** The renderer accepts pushes to `main` only and no tag pushes. It triggers on PRs regardless of base branch and has no path filter (`.github/workflows/esz-ci.yml:6-10`). A PR targeting another branch therefore gets full verification, as does a documentation-only change. The record cannot restrict this further. There is no early success path.
- **Runner setup.** The renderer explicitly reports `buildx` and `coreutils` as gaps. It does not install either. Both Linux hosts must supply the Docker Buildx plugin with BuildKit and GNU `timeout`. The POM requires `docker build` support for `--load` and `--platform`. The native daemon must permit loopback registry access. Git and Docker are runner prerequisites. The workflow selects Temurin 17 in line with the base image, and Python 3.12 for the standard-library checker (minimum 3.9 per `ci/esz/check.py:3`). No system Maven, Node, Helm, external DB or service cluster is required.
- **First run.** Validate public downloads, JDK and plugin compatibility, actual Surefire counts, memory and disk use, image loading, manifest resolution, SQL initialization, probe responses and SBOM subjects on the four-processor arm64 host. A missing registry or invalid toolchain can prevent the shared test/build steps from starting and fails verification. No trial has run. The 60-minute Actions cap can cut off evidence collection during a stall.
- **Evidence limits.** The checks assume a trustworthy, isolated checkout and local daemon. Working tree guards and commit checks do not prove reproducibility, detect all ignored inputs or protect against malicious build code. Floating base tags can change. Baseline drift is reported, not a blocking policy (`ci/esz/check.py:1357-1371`). The helper attempts cleanup at finish. An interrupted run may leave Docker resources. Local caches can persist.
- **Isolation.** Standalone HSQLDB reads leave the default Docker profile, cloud services, deployment configuration, other applications, MySQL, production caching, observability and the rest of the owner's exclusions unverified. Only the ESZ workflow has the publication limits above.

## To accept

A yes authorizes copying exactly the 11 files listed under The change from `WORK/out/tree` to matching paths under `WORK/repo`, keeping `ci/verify` executable. If a destination has appeared or changed outside the diff, it will not be overwritten. The proposal, diff and choices stay outside the repository.

From the repository root, the following command will then create `.esz/accepted.json`. It includes the root and selected POMs, wrapper launcher, JAR and settings, existing Dockerfile, runtime and test configuration, logging and the exact database scripts. The checker adds the fixed generated files automatically (`ci/esz/check.py:1957-1978`). There is no proposed Dockerfile or ignore file to list as generated.

```sh
python3 ci/esz/check.py accept \
  --input pom.xml \
  --input mvnw \
  --input .mvn/wrapper/maven-wrapper.jar \
  --input .mvn/wrapper/maven-wrapper.properties \
  --input docker/Dockerfile \
  --input spring-petclinic-customers-service/pom.xml \
  --input spring-petclinic-customers-service/src/main/resources/application.yml \
  --input spring-petclinic-customers-service/src/main/resources/logback-spring.xml \
  --input spring-petclinic-customers-service/src/main/resources/db/hsqldb/schema.sql \
  --input spring-petclinic-customers-service/src/main/resources/db/hsqldb/data.sql \
  --input spring-petclinic-customers-service/src/test/resources/application-test.yml \
  --input spring-petclinic-vets-service/pom.xml \
  --input spring-petclinic-vets-service/src/main/resources/application.yml \
  --input spring-petclinic-vets-service/src/main/resources/logback-spring.xml \
  --input spring-petclinic-vets-service/src/main/resources/db/hsqldb/schema.sql \
  --input spring-petclinic-vets-service/src/main/resources/db/hsqldb/data.sql \
  --input spring-petclinic-vets-service/src/test/resources/application-test.yml
```

Acceptance does not commit, push or run the build. A separately requested trial would use a disposable clone of the accepted commit on an isolated Linux arm64 account with no accessible registry login, release token or key. Its first review artifact is `ci-out/CARD.md`, backed by `ci-out/result.json`, logs and reports.
