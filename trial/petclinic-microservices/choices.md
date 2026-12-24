# The owner's choices for this repository

## What the pipeline promises

- Requirement: "Every change to one of the two services ends in an image of each, made from the tested commit, and each answers over HTTP by itself."
- Requirement: "A failure of one service is never covered by the other. If one image is missing or wrong, the run fails and says which."
- Requirement: "The tests really run, every time. An old result does not count."
- Requirement: "No step needs a secret."
- Units and images: two services of this repository, in one pipeline. Customers gives the image `customers-service`, Vets gives the image `vets-service`.
- Priority: when two wishes collide, reliable evidence comes before a short run, and a small image before an easy debugging session.

## Checks

- Build tool: Maven, through the wrapper of the repository.
- Java: 17, and no other version.
- Tests: mandatory, in two scopes, one for each service, each with its own fresh report. Each has to pass by itself: one never stands in for the other. Together they hold every test that the project has for these two services.
- Analysis: the pipeline adds none of its own. If the project already runs one for these two services, name it in the proposal.
- SBOM: advisory, one for each image. It names its image by the digest that was tested.
- Image scan for vulnerabilities: off. "We do not want a scan in this pipeline."

## The images

- They are built the way the project documents it first, from its shared Dockerfile through the Maven profile `buildDocker`. No Dockerfile is added or changed. If the profile cannot do what this pipeline needs, say what is missing and propose the smallest deviation.
- The names on the machine belong to the run. Never use or overwrite the project's own `springcommunity/…:latest`.
- The platform is the one of the machine that runs the pipeline.
- The build publishes nothing.

## The smoke tests

- Each image is started alone, with its built-in database and the project's own sample data. No config server, no discovery server and no other service runs beside it.
- Customers: `GET /owners` returns HTTP 200 and a fixed, distinctive value from the sample data. Vets: `GET /vets`, the same way. Find and propose both values, record them, and never derive them at run time.
- The settings that this needs come in from outside, at the start of the container. The proposal names each of them, and says what a probe with these settings leaves unverified.

## Flow and versions

- The mainline is `main`. Pull requests are verified only.
- There are no release lines. The other branches and the tags stay outside this pipeline.
- Versions follow the rule `revision`.
- Publication: none. The images stay in the disposable registry of the run, and nothing is deployed.

## The place

- The first accepted run is on Linux on arm64, with 4 processors and about 8 GB of memory for everything together.
- The same pipeline then runs in GitHub Actions, on a native Linux runner there.

## Left out

These are not part of this pipeline: the other six services (Visits, GenAI, API Gateway, Admin Server, Config Server and Discovery Server), the tests of the front end, the Helm chart and its workflows, the images for Grafana and Prometheus, the buildpack images, MySQL, the start under Docker Compose, and coverage.

## Left to you

Decide these, and say in the proposal what you decided and why: the exact commands, their order and the places of the reports; whether tests and images come from one Maven run or from several; how the platform is found and passed on; the settings of each smoke test; the tool and the format of the SBOMs; the prerequisites that the record names; the time limits.
