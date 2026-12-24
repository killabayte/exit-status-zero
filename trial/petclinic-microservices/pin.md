# Spring Petclinic Microservices: the pin and what was read at it

Part of #12. This file is the trial's own record. The agents that generate the pipeline get [`choices.md`](choices.md) and an untouched checkout, and not this file. In the choices the operator of the trial plays the owner of the repository. Nobody of the Petclinic project takes part, and nothing is sent to it.

Everything here was read from files, from Git and from public pages. **No command, build or test of the project was run**, and none runs before a generated change is accepted.

## The pin

| | |
| --- | --- |
| URL | <https://github.com/spring-petclinic/spring-petclinic-microservices> |
| Revision | `f0520b15fdff4b6eb46b7fdcc43b5c53e38aa105` |
| Branch and date of the commit | `main`, 2026-12-23, the newest commit when it was read |
| Read on | 2026-12-24 |
| Licence | Apache-2.0 |

256 files, eight Maven modules, Spring Boot 4.2.1, Java 17. **Upstream is green at the pin:** its workflow `Java CI with Maven` ran `mvn -B package` for all eight modules in one minute. Customers has 8 tests and Vets has 1; none was skipped.

## Why this project, and why two of its services

It is the one project of the trial that yields several images from one repository. Two business services, Customers and Vets, are enough to show what several images add: a shared build, a scope of tests for each, an image that is missing, one image that passes for the other, and an SBOM for each. All eight would add the configuration and discovery servers, a gateway and a service that wants an API key.

## Facts at the pin

- **One Dockerfile for all services**, `docker/Dockerfile`. The Maven profile `buildDocker` runs `docker build` with it in the phase `install`, once for each module.
- **Its defaults do not fit the choices.** The platform is `linux/amd64`, and the names are `springcommunity/<module>:latest`. Both are properties: `container.platform`, `docker.image.prefix` and `docker.image.tag`.
- **The parent does the build only in the modules that name the plugin.** Both services in scope do.
- **The tests of a module run in the same Maven call as its image,** unless they are switched off. A test that fails in Customers stops the reactor before Vets, unless Maven is told to go on.
- **An image does not start alone by default.** The Dockerfile sets the profile `docker`, which makes the config server at `config-server:8888` compulsory. Without that profile the import is optional.
- **The sample data does not load by itself.** It lies in `db/hsqldb/` of each service, and Spring Boot looks for `schema.sql` and `data.sql` at the root of the class path. The settings that name the place are in the configuration repository of the project, outside this one. A probe that starts the image alone has to bring them, or it gets an empty list with HTTP 200, or an error.
- **The port as well.** `EXPOSE` says 8081 for both services. Nothing in this repository sets `server.port`.
- **Eureka and Zipkin** are clients in both services. Alone they log errors and do not stop the start, as far as the code says.
- **Tags** are lightweight (`v4.2.0` and older), and the version in the POM is 4.2.1.
- **Neither base image is pinned:** `eclipse-temurin:17`, which exists for arm64.

## When the example may be called a success

- `ci/verify` exits 0 from a clean checkout with the accepted change, without a model or a skill.
- The two scopes have fresh reports with 8 and 1 cases, and none was skipped. The numbers are read by hand.
- `result.json` has two images with two digests. Each was probed alone and answered with a value from its own sample data, and each has its own SBOM. Both SBOMs are a condition of this trial. In `ci/verify` they are advisory: a missing or exchanged one must be reported as missing, and does not have to fail the run.
- No name `springcommunity/…` was created or changed on the machine, and nothing was published.
- **A failure of one image is not covered by the other.** This is tried on the accepted pipelines on purpose: the report of one service missing while the other passes, one image removed before its push, one put in the place of the other, and the two SBOMs exchanged.
- A generation that needed corrections is told apart from one that did not.

## The place

The accepted pipelines run in a virtual machine made like the one of [Datasette](../datasette/pin.md), closed to the operator's machine and deleted afterwards, with 4 processors and 8 GB of memory. Then each runs in GitHub Actions, in a disposable private repository: one pull request for each, one push to the mainline, and one tag, which must start nothing.

## The skills and the agents

One session each of Claude Code and Codex, started outside the checkout, with the same request and the same choices. The skills are version 0.1.9. They describe several images in one record, and name neither Maven's reactor nor this project.
