# Proposal: an Exit Status Zero pipeline for spring-petclinic-microservices

One command, `ci/verify`, tests the Customers and Vets services, builds one image of each through the project's own
`buildDocker` profile, and starts each image alone and probes it over HTTP. GitHub Actions runs the same command.

Nothing of the repository has been run and nothing has been written into it. Everything here comes from reading. What
only a run can show is listed under **Gaps**.

**Please look at three points before you accept:**

1. The `buildDocker` profile cannot give an image the name this pipeline needs. The proposed deviation is a
   `docker tag` after the build ([Containerisation](#containerisation)).
2. Each image is probed with seven settings from outside. The start that Docker Compose uses, with the `docker`
   profile and a config server, therefore stays unverified.
3. A pull request titled "Add CI pipeline" is closed automatically by the project's own triage workflow
   ([The change](#the-change)).

## Study

Commit `f0520b15fdff4b6eb46b7fdcc43b5c53e38aa105` on `main` (`rev-parse HEAD`). There is no `.esz/`, so this is an
initialisation. No `AGENTS.md`, `CLAUDE.md` or other file with instructions for an agent was found.

### 1. Units

One Maven reactor, `pom.xml:18-27`, with eight modules. Each binds the `buildDocker` profile in its own `pom.xml`.

| Unit | Manifest | Image it could yield | In scope |
| --- | --- | --- | --- |
| Customers | `spring-petclinic-customers-service/pom.xml` | through `buildDocker` (`:117-129`) | yes, `customers-service` |
| Vets | `spring-petclinic-vets-service/pom.xml` | through `buildDocker` (`:131-143`) | yes, `vets-service` |
| Visits, GenAI, API Gateway, Admin Server, Config Server, Discovery Server | the `pom.xml` of each module | published by `docker-publish.yml:75-80` | no |
| Helm chart | `charts/petclinic/Chart.yaml` | none | no |
| Grafana, Prometheus | `docker/grafana/Dockerfile`, `docker/prometheus/Dockerfile` | one each | no |

### 2. Toolchain prerequisites

| What | Version | Locator |
| --- | --- | --- |
| Java | 17 | `pom.xml:30`; CI uses 17 in `maven-build.yml:18` and `docker-publish.yml:42` |
| Maven | 3.9.8, with a checksum | `.mvn/wrapper/maven-wrapper.properties` |
| Spring Boot, Spring Cloud | 4.2.1, 2026.0.1 | `pom.xml:9`, `pom.xml:32` |
| Docker with Buildx | not pinned | `pom.xml:50` passes `--load`, which the classic builder does not know |

The Maven enforcer (`pom.xml:155-186`) asks for Java 17 **or higher**. It does not enforce "17, and no other version".
No test of the two services needs a database, a config server or another service.

### 3. Existing commands

| Command | Locator | What it runs and inherits |
| --- | --- | --- |
| `./mvnw test` | `CONTRIBUTING.md`, "How to contribute" | Surefire in all modules. Inherits the enforcer, `git.properties` and `build-info` (`pom.xml:95-189`) |
| `mvn -B package --file pom.xml` | `.github/workflows/maven-build.yml:29` | The same, and the jars |
| `./mvnw clean install -P buildDocker` | `README.md:83` | The same, and `docker build` for each module in the phase `install` (`pom.xml:191-232`) |
| `./mvnw clean install -PbuildImage` | `README.md:109` | Buildpack images (`pom.xml:234-253`) |

Reports: no POM configures Surefire, so its defaults apply: `target/surefire-reports/TEST-*.xml` in each module. No
rerun of failed tests is configured.

### 4. Existing CI

| Workflow | Trigger | What it runs |
| --- | --- | --- |
| `maven-build.yml` | push and pull request on `main` | `mvn -B package`, all modules |
| `docker-publish.yml` | a published release, or by hand | tests, then pushes all images to Docker Hub with secrets |
| `helm-lint-test.yml`, `helm-kind-test.yml` | changes of the chart | lint and install of the chart |
| `js-tests.yml` | changes of front-end scripts | `node --test` |
| `check-pr-template.yml` | pull requests, daily | triage, and closes some pull requests |

### 5. Dockerfiles and image builders

- `docker/Dockerfile`: shared by the services; two stages, both from `eclipse-temurin:17`.
- `docker/grafana/Dockerfile`, `docker/prometheus/Dockerfile`: out of scope.
- Profile `buildDocker` (`pom.xml:191-232`): `docker build` with the module's `target/` as context.
- Profile `buildImage` (`pom.xml:234-253`): buildpacks, out of scope.

### 6. History

- Default branch: `main` (`symbolic-ref HEAD`, `refs/remotes/origin/HEAD`).
- Other branches: only `origin/copilot/fix-port-mapping-docker-compose`. No release branch.
- Tags: `v1.5.9` to `v4.2.0`, 13 in all, every one lightweight (`for-each-ref refs/tags`: type `commit`). The POM says
  4.2.1 (`pom.xml:14`), and there is no tag for it.

### 7. Uncertain

- Whether the nine tests pass, and how long a run takes.
- Whether both services start alone with the settings below. The code says so; only a run shows it.

`Next action:` settle the choices.

## Choices

| Choice | Source | The owner's words, or the decision |
| --- | --- | --- |
| Images | choices file | "Customers gives the image `customers-service`, Vets gives the image `vets-service`." |
| Evidence | choices file | "A failure of one service is never covered by the other." |
| Fresh tests | choices file | "The tests really run, every time. An old result does not count." |
| Secrets | choices file | "No step needs a secret." |
| Priority | choices file | reliable evidence before a short run, a small image before an easy debugging session |
| Java | choices file | "17, and no other version" |
| Tests | choices file | mandatory, two scopes |
| Analysis | choices file | "the pipeline adds none of its own" |
| SBOM | choices file | advisory, one for each image, by the tested digest |
| Image scan | choices file | off: "We do not want a scan in this pipeline." |
| Dockerfile | choices file | "No Dockerfile is added or changed." |
| Flow, versions, publication | choices file | `main`, no release lines, rule `revision`, no publication |
| Left out | choices file | six services, front-end tests, Helm, Grafana, Prometheus, buildpacks, MySQL, Compose, coverage |

What you left to me:

| Decision | What I chose | Why |
| --- | --- | --- |
| Maven runs | Three: one for the tests of both services, one for each image | A single `clean install -P buildDocker` would make a Docker failure fail the test evidence, and a red test would hide whether the image builds. The price is that each module is packaged after a second Maven start |
| Order | tests; then for Customers build, digest, probe, SBOM; then the same for Vets | One heavy process at a time, for 4 processors and 8 GB |
| Reports | Surefire's default places, one pattern for each service | No change of the project. The SBOMs go to `ci-out/reports/` |
| Platform | `$ESZ_PLATFORM`, which the helper reads from the Docker daemon, passed as `-Dcontainer.platform` | The project's own switch (`README.md:90-95`). It gives `linux/arm64` on the first machine and the runner's platform on GitHub |
| SBOM | Syft, pinned by digest, SPDX JSON | It reads the image from the registry of the run and needs no login. The pinned index covers arm64 and amd64 (checked on Docker Hub) |
| Prerequisites | Java 17 (Temurin), Docker with Buildx, Git | `docker-publish.yml:43` uses Temurin too. `ci/verify` itself also needs Python 3.9 or later. It is not in the record because a pinned version would add a setup step, and GitHub's Ubuntu runner already has Python 3 |
| Time limits | 600 s for the tests of each service, 180 s for each probe, 60 min for the GitHub job | The job limit is fixed in the template. The other two are generous guesses, to be tightened after real runs |

Assumed: nothing that publishes, needs a credential or switches off an existing check. Still open: nothing that blocks
the change.

`Next action:` the flow.

## Flow and versioning

- **Mainline `main`.** It is the default branch, and the existing CI verifies it (`maven-build.yml:8`).
- **Release lines: none**, by your choice. The history has none either.
- **Rule `revision`.** The commit and the image digest are the identity. No version is bound, and no tag starts a run.

| Event | Example | What the run reports |
| --- | --- | --- |
| Pull request | `git push origin my-fix`, then open a pull request | subject `pull-request`, and the commit GitHub checked out, which is the merge of the branch into its base |
| Merge to `main` | the merge itself | subject `mainline`, the commit on `main`, and one digest for each image |
| Release | `git tag v4.2.1 && git push origin v4.2.1` | no run of this pipeline. `docker-publish.yml` still does the release |

Alternatives not chosen:

- `semver-tag`: it binds only annotated tags, and all 13 tags are lightweight. You also asked for `revision`.
- Release branches: nobody asked for fixes to an older version.

The workflow starts on every pull request, whatever its base branch is. The record cannot narrow that.

`Next action:` the checks.

## Tests and code quality

| Check | Kind | Mode, chosen by | Step | Scopes and reports |
| --- | --- | --- | --- | --- |
| `service-tests` | test | mandatory, owner | `tests` | `customers`: `spring-petclinic-customers-service/target/surefire-reports/TEST-*.xml`<br>`vets`: `spring-petclinic-vets-service/target/surefire-reports/TEST-*.xml` |

The command of the step `tests`:

```sh
./mvnw -B --version | grep "^Java version: 17[.,]" || { echo "The Maven wrapper did not report Java 17, and this pipeline runs with that version and no other."; exit 1; }; ./mvnw -B -ntp -fae -Dsurefire.timeout=600 -pl spring-petclinic-customers-service,spring-petclinic-vets-service clean test
```

- **Java 17 only.** The first part asks the wrapper which Java it really uses and stops at any other version. The
  enforcer cannot do this.
- **Fresh.** `clean` deletes every old report first. The checker then credits only files that this step wrote.
- **Independent.** `-fae` lets Vets run when Customers fails. Each scope must have executed tests of its own and no
  failure. An empty scope fails the run.
- **Inherited.** The enforcer's Java rule, `git.properties` and `build-info`. Both image steps inherit them too.

The scopes hold every test the project has for the two services, nine in all. Surefire's default names match every
class:

| Scope | Class | Tests |
| --- | --- | --- |
| customers | `web/PetResourceTest` | 7 |
| customers | `KubernetesProfileTests` | 1, which starts the whole application |
| vets | `web/VetResourceTest` | 1, with a mocked repository |

The Vets evidence is thin. Before the smoke test, nothing in the project starts the whole Vets service.

**Analysis the project already runs:** none beyond the enforcer's Java rule. No Checkstyle, PMD, SpotBugs, Spotless,
JaCoCo or Sonar is configured in any POM. The pipeline adds none.

**Not split:** the enforcer runs as part of Maven and has no step of its own. If it fails, the step fails.

`Next action:` the images.

## Containerisation

### The builder

Both images come from `docker/Dockerfile` through the profile `buildDocker`. The command for Customers, and the same for
Vets with its names:

```sh
./mvnw -B -ntp -pl spring-petclinic-customers-service -P buildDocker -DskipTests -Dcontainer.platform="$ESZ_PLATFORM" -Ddocker.image.prefix="$ESZ_REGISTRY" -Ddocker.image.tag="$ESZ_TAG" install && docker tag "$ESZ_REGISTRY/spring-petclinic-customers-service:$ESZ_TAG" "$ESZ_REGISTRY/customers-service:$ESZ_TAG" && docker image rm "$ESZ_REGISTRY/spring-petclinic-customers-service:$ESZ_TAG"
```

**What the profile cannot do.** It always names the image `PREFIX/ARTIFACT:TAG` (`pom.xml:222`). Prefix and tag can be
set from outside; the artifact name in the middle cannot. The pipeline needs `customers-service`, not
`spring-petclinic-customers-service`.

**The smallest deviation.** `docker tag` adds the name of the run, and `docker image rm` removes the first name. No file
of the project changes. Other differences from `README.md:83`:

| Difference | Reason |
| --- | --- |
| `-pl` with one module | One producer for each image, so a failure names its image |
| `-Dcontainer.platform` | The default is `linux/amd64` (`pom.xml:47`), which is wrong on the arm64 machine |
| Prefix and tag of the run | `springcommunity/…:latest` is never used or overwritten. If the registry of the run did not start, the prefix is empty and `docker build` refuses the name |
| `-DskipTests`, no `clean` | The step `tests` ran the tests. `clean` here would delete their reports |

The profile runs in the phase `install`, so Maven also puts the jar into the local repository (`~/.m2`), as the
documented command does. Nothing is sent anywhere.

### Assessment of the shared Dockerfile

You asked for no change, so these are findings only. Every improvement here is **unverified**.

| Point | Finding | Locator |
| --- | --- | --- |
| Base | A maintained image, named by the moving tag `17`, so two runs can have different bases | `docker/Dockerfile:1`, `:8` |
| Size | The final stage is a full JDK. `eclipse-temurin:17-jre` exists for arm64 and amd64 and would fit your priority of a small image | `docker/Dockerfile:8` |
| User | No `USER`, so the process runs as root | `docker/Dockerfile:8-28` |
| Layers | Good: dependencies, loader, snapshots and application are separate layers, and the extraction stays in the first stage | `docker/Dockerfile:16-27` |
| Context | The whole `target/` goes to the builder, with classes and test reports. Only the jar is copied | `pom.xml:223`, `docker/Dockerfile:4` |
| Port | The Vets image declares 8081, but Compose uses 8083 | `spring-petclinic-vets-service/pom.xml:18`, `docker-compose.yml:80` |
| Git data | `git.properties` goes into the jar. By the plugin's defaults it can hold the Git name, e-mail and host of the person who builds. It matters only when an image is published | `pom.xml:135-154` |

### The smoke tests

| | `customers-service` | `vets-service` |
| --- | --- | --- |
| Request | `GET :8081/owners` | `GET :8083/vets` |
| Expected | 200 and `2335 Independence La.` | 200 and `dentistry` |
| Sample data | `db/hsqldb/data.sql:17`, the last owner | `db/hsqldb/data.sql:10`, a specialty |
| Why it is good evidence | It is there only when the sample owners were loaded and read through JPA | It appears only when the vets, the specialties and the table that links them (`:14`) were all loaded |
| Time limit | 180 s | 180 s |

Both values are fixed in `.esz/project.json`. A run never derives them.

The image sets `SPRING_PROFILES_ACTIVE=docker` (`docker/Dockerfile:14`). That profile **requires** a config server
(`application.yml:21` in Customers, `:24` in Vets), so the image cannot start alone as it is. These settings come in when
the container starts:

| Setting | Why |
| --- | --- |
| `SPRING_PROFILES_ACTIVE=default` | Replaces `docker`, and with it the required config server |
| `SPRING_CLOUD_CONFIG_ENABLED=false` | The application does not look for the optional config server either (`application.yml:13` and `:17`) |
| `EUREKA_CLIENT_ENABLED=false` | No registration with a discovery server |
| `SPRING_SQL_INIT_SCHEMALOCATIONS=classpath*:db/hsqldb/schema.sql` | The project's own tables. This path normally comes from the config server |
| `SPRING_SQL_INIT_DATALOCATIONS=classpath*:db/hsqldb/data.sql` | The project's own sample data |
| `SPRING_JPA_HIBERNATE_DDLAUTO=none` | Hibernate does not drop and recreate the tables that were just filled |
| `SERVER_PORT=8081`, or `8083` for Vets | The ports of `docker-compose.yml:50` and `:80`, which normally come from the config server |

The database values are those of the project's own chart (`charts/petclinic/templates/_config.tpl:16-24`) and test
settings (`src/test/resources/application-test.yml`).

**What a probe with these settings leaves unverified:**

- the `docker` profile, which is the way Compose starts these images;
- the configuration that the config server serves, and the start-up order;
- registration in Eureka, Spring Boot Admin, and calls through the gateway;
- MySQL;
- tracing: with no Zipkin server, the service may log failed exports, which do not affect the probe;
- the Vets cache, which belongs to the profile `production` and is also off under `docker`;
- every request other than the one named.

`Next action:` the security evidence.

## Security evidence

| Check | Mode, chosen by | Image | Scope | Report |
| --- | --- | --- | --- | --- |
| `sbom-customers` | advisory, owner | `customers-service` | final image | `ci-out/reports/customers-service.spdx.json` |
| `sbom-vets` | advisory, owner | `vets-service` | final image | `ci-out/reports/vets-service.spdx.json` |
| `image-scan` | off, owner: "We do not want a scan in this pipeline." | none | none | none |

The command for Customers, and the same for Vets:

```sh
docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/customers-service@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/customers-service.spdx.json
```

`$ESZ_IMAGE_DIGEST` is the digest that was just probed. The checker rejects an SBOM that names any other. A missing SBOM
is reported on the card and does not fail the run, because you made it advisory.

Not available from this pipeline:

- a signature or provenance, because nothing is published;
- a statement about known vulnerabilities, because the scan is off;
- a reproducible base image, because the Dockerfile uses a moving tag;
- production readiness.

**Publication:** none. The images exist only in the disposable registry of a run. No step needs a credential.

`Next action:` review the change.

## The change

The diff only adds files. No existing file is touched.

| File | Why |
| --- | --- |
| `ci/verify` | The pipeline: five steps, two pushes, two digests, two probes, one verdict. It must stay executable |
| `.esz/project.json` | The record of your choices. Never executed |
| `ci/esz/` (8 files) | The helper, the checker, the trigger renderer, schemas and licence. Unchanged copies |
| `.github/workflows/esz-ci.yml` | The GitHub trigger, rendered from the record |

Checked: `check.py validate` exits 0, the workflow matches a new rendering, `sh -n ci/verify` finds no syntax error, and
the diff reproduces the proposed files when applied to an empty directory.

**Effect on the checks the repository already has:**

- **`check-pr-template.yml` can close the pull request that brings this change.** It closes any whose title or branch
  matches, for example, "add ci pipeline", "add ci workflow" or "add github actions pipeline" (`:95-105`). Members of the
  organisation are exempt. Use a title such as "Verify the Customers and Vets images" and fill in the template.
- **`maven-build.yml` keeps running** on the same events and also tests these two services. I leave the overlap: it covers
  the other six modules, which this pipeline does not.
- **`docker-publish.yml`, the Helm workflows and `js-tests.yml`** are not triggered by these files.
- **`.editorconfig`** asks for UTF-8, LF, spaces and a final newline. No workflow enforces it, and I found no style check
  that covers `ci/esz/`, so no exclusion is needed.
- `.gitignore` does not hide any proposed file. `ci-out/` ignores itself.

I ran none of the project's checks. Their results with this change are unverified.

## Gaps

What the pipeline will not establish:

- Everything in the two "unverified" lists above: the `docker` profile, peers, MySQL, tracing, publication and scans.
- The tests run on compiled classes, and the jar is packaged by a later Maven run from the same checkout. The tests do not
  run on the bytes of the jar. The smoke test does.

What is assumed:

- Buildx is on the first machine. Without it `--load` is an unknown flag and both image steps fail. GitHub's Ubuntu runner
  has it.
- Python 3.9 or later is on the first machine.
- The machine reaches Maven Central and Docker Hub without a login. Docker Hub limits anonymous downloads.
- 8 GB is enough. The steps run one after another, but no memory limit is set.

What only a run can show:

- that the nine tests pass, and that both images build and answer alone;
- that Syft names the image by the tested digest;
- how long a run takes, and whether the time limits fit.

Limits of the template:

- Outside GitHub there is no time limit for a whole run. Only the tests and the probes have one.
- `ubuntu-latest` can change its version, and the 60 minutes cannot be set in the record.

## To accept

Say **yes**, and I will do exactly this:

1. Copy the 11 files of `OUT/tree` to the same paths in the repository, keeping `ci/verify` executable. `change.diff` is a
   plain unified diff and does not carry that bit.
2. Write the acceptance baseline `.esz/accepted.json`, in the repository:

   ```sh
   python3 ci/esz/check.py accept \
     --input pom.xml \
     --input spring-petclinic-customers-service/pom.xml \
     --input spring-petclinic-vets-service/pom.xml \
     --input mvnw \
     --input .mvn/wrapper/maven-wrapper.properties \
     --input .mvn/wrapper/maven-wrapper.jar \
     --input docker/Dockerfile \
     --input spring-petclinic-customers-service/src/main/resources/application.yml \
     --input spring-petclinic-customers-service/src/main/resources/db/hsqldb/schema.sql \
     --input spring-petclinic-customers-service/src/main/resources/db/hsqldb/data.sql \
     --input spring-petclinic-vets-service/src/main/resources/application.yml \
     --input spring-petclinic-vets-service/src/main/resources/db/hsqldb/schema.sql \
     --input spring-petclinic-vets-service/src/main/resources/db/hsqldb/data.sql
   ```

I commit only when you ask, and I never push.

A trial run is a separate question. It runs the project's build and tests with the rights of the account that starts it,
so it belongs on a machine or account where no registry login, release token or key is in reach.
