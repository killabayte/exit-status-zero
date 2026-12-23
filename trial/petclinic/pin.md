# Spring Petclinic: the pin and what was read at it

Part 1 of #9. This file is the trial's own record. The agent that generates the pipeline gets [`choices.md`](choices.md) and an untouched checkout, and not this file: the findings below are for the agent to make by itself. In the choices the operator of the trial plays the owner of the repository. Nobody of the Petclinic project takes part, and nothing is sent to it.

Everything here was read from files, from Git and from public pages. **No command, build or test of Petclinic was run**, and none runs before the generated change is accepted.

## The pin

| | |
| --- | --- |
| URL | <https://github.com/spring-projects/spring-petclinic> |
| Revision | `3be767b4d6ebde5e331302c546d31a3e6884737c` |
| Branch and date of the commit | `main`, 2026-12-14, the newest commit when it was read |
| Read on | 2026-12-23 |
| Licence | Apache-2.0 |

134 files. One lightweight tag, `1.5.x`, and no Dockerfile for the application: `README.md:45` says so and names `./mvnw spring-boot:build-image`. The one Dockerfile of the repository is for the development container.

**Upstream is green at the pin.** Its workflow `Java CI with Maven` ran `./mvnw -B verify` on x86-64 with Java 17: 84 tests, no failure and none skipped, 1 minute and 16 seconds. MySQL has 2 of the 84 and PostgreSQL 2, so 80 are left for the third scope. The Gradle workflow is green too.

## Facts at the pin

- **Two builds side by side**, `pom.xml` and `build.gradle`: Spring Boot 4.2.0, Java 17, Maven 3.10.2 from a wrapper that is a script and downloads Maven.
- **What Maven runs before any test.** The formatter check (`spring-javaformat:validate`) and Checkstyle with the one rule against `http://` links (`nohttp`), both in the phase `validate`, both stopping the build. So a formatter violation stops every test, unless the formatter is switched off in the commands that test and package.
- **The image goal runs the build up to `package` again**, with its tests, unless it is told not to.
- **The database tests skip themselves without Docker.** `MySqlIntegrationTests` by its annotation (`disabledWithoutDocker`), `PostgresIntegrationTests` by an assumption. Those skips alone do not fail Maven.
- **PostgreSQL comes from `docker-compose.yml`**, started by Spring Boot through the command `docker compose`, which is a package of its own on Ubuntu. It publishes the fixed port 5432 of the machine, so runs at the same time on one machine can contend for it. Spring Boot stops the container at the end and by its default does not remove it.
- **MySQL comes from Testcontainers**, on a free port, with a helper container that cleans up.
- **Neither database is pinned by digest**: `mysql:26.10` and `postgres:19.0`. Both have an image for arm64.
- **The builder of the image is not pinned either.** Spring Boot 4.2.0 takes `paketobuildpacks/ubuntu-resolute-builder:latest`, which exists for arm64. The runtime is downloaded during the build.
- **`target/` is shared.** Maven commands that run tests one after the other, with the default place `target/surefire-reports`, can leave the reports of the earlier one there.
- **A test about a race.** `PetClinicConcurrencyTests` starts two requests at once and expects exactly one to succeed. If it fails now and then, that is a finding about the project.
- **The start page** has the title `PetClinic :: a Spring Framework demonstration`, from the messages in the language of the request.

## The trap that ESZ brings along

**The project's rule against `http://` links is expected to reject a file of ESZ.** The rule reads every file under the root of the repository. `ci/esz/LICENSE`, which the skills copy since version 0.1.4, is the text of the Apache licence with its two `http://` links, and the allow list of the rule has no entry for them. The project's own copy of the licence says `https://` in the same two places. The rule and its list were applied to the files of ESZ by a small script on 2026-12-23; the rule itself was not run.

So `./mvnw test` is expected to fail in `validate` as soon as the generated files are in the repository, unless the change also tells the rule about `ci/esz/`. The files of `ci/esz/` themselves are to stay unchanged copies. If the agent does not see this, the first run shows it.

## When the example may be called a success

- `ci/verify` exits 0 from a clean checkout with the accepted change, without a model or a skill.
- The three scopes have fresh reports with 80, 2 and 2 cases at this pin, and none was skipped. **Our checker proves less by itself:** it asks for at least one case that ran in each scope, and does not fail a scope for a skipped case beside it. The numbers are read by hand.
- The image was built by the project's own goal from the tested commit, was not published, and answered the smoke test from the digest of the run.
- The formatter check is listed by itself, and nothing else depends on it.
- A generation that needed corrections is told apart from one that did not.

## The place

The accepted pipeline runs in a virtual machine made like the one of [Datasette](../datasette/pin.md), closed to the operator's machine and deleted afterwards, with 8 GB of memory, Java 17 and `docker compose` in addition. The operator's machine is an Apple M1 Pro with 10 processors, 16 GB of memory and about 207 GB of free disk.

Not known before the first accepted run: whether Maven, a database and the image builder fit into that memory together, how long the build takes without any cache, and whether the image goal gets along with the Docker of the guest.

## The skills and the agent

One session of Claude Code (2.1.357 today), started outside the checkout. The skills are version 0.1.6, tree `435ff2eff079e48256282b4c1f61af680cd7a1c7` of `skills/` on `main` at `8dfbffb`. They tell the agent to look for a style rule of the project that would reject the copies of ESZ, and to propose the narrowest exclusion. They do not name the rule against `http://` links, Maven's `validate` or `docker compose`. That is on purpose: they are changed only after a gap was seen.
