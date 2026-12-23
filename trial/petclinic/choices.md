# The owner's choices for this repository

## What the pipeline promises

- Requirement: "Every change ends in an image that is made from the tested commit and answers over HTTP."
- Requirement: "The application is tested against both databases that it supports beside the built-in one. A run without them does not count as verified."
- Requirement: "The tests really run, every time. An old result does not count."
- Requirement: "No step needs a secret."
- Unit and image: the one application at the root of the repository. One image, named `petclinic`.
- Priority: when two wishes collide, reliable evidence comes before a short run, and a small image before an easy debugging session.

## Checks

- Build tool: Maven, through the wrapper of the repository. Name the Gradle build in the proposal as the alternative, and do not run it in the pipeline.
- Java: 17, and no other version.
- Tests: mandatory, in three scopes, each with its own fresh report. Each has to pass by itself: one never stands in for another. Together they hold every test that `./mvnw test` runs in this repository, and no test belongs to two of them.
  - MySQL: `MySqlIntegrationTests`.
  - PostgreSQL: `PostgresIntegrationTests`.
  - Everything else.
- A database test that was skipped is a missing result, and not a passed one.
- Analysis: the formatter check of the project, `spring-javaformat:validate`, is advisory and stands by itself. The project's own build stops at a violation. In this pipeline a violation is listed, and the tests and the image still run.
- All other checks that stop the project's own build remain mandatory. Propose and justify the narrowest necessary exception for files that the pipeline itself brings.
- SBOM of the final image: advisory. It names the image by the digest that was tested.
- Image scan for vulnerabilities: off. "We do not want a scan in this pipeline."

## The image

- It is built the way the project documents it, with the image goal of its Spring Boot plugin. No Dockerfile is added.
- The goal itself publishes nothing.

## The smoke test

- The application starts by itself, with its built-in database and no other service.
- Require `GET /` to return HTTP 200 and a distinctive, fixed text from the start page. Find and propose that text, record it, and never derive it at run time.

## Flow and versions

- The mainline is `main`. Pull requests are verified only.
- There are no release lines. The other branches and the one tag stay outside this pipeline.
- Versions follow the rule `revision`.
- Publication: none. The image stays in the disposable registry of the run, and nothing is deployed.

## The place

- The first accepted run is on Linux on arm64, with 4 processors and about 8 GB of memory for everything together.

## Left out

These are not part of this pipeline: the Gradle build, a native image, the generation of the style sheets, the Kubernetes files and their workflow, the development container, and coverage as a check.

## Left to you

Decide these, and say in the proposal what you decided and why: the exact commands, their order and the places of the reports; how the three scopes are selected; how the formatter check is separated from the build; whether the image step tests again; what the databases of the tests need on the machine, and what they leave behind; the tool and the format of the SBOM; the prerequisites that the record names; the time limits.
