---
name: esz-image
description: For each Docker image an Exit Status Zero CI pipeline promises, assess the builder the project already has (a Dockerfile, Jib, the Spring Boot image goal, a build profile) or propose a lean and secure Dockerfile, and define the build step and the smoke test that proves the image runs. Use after esz-choices, or when asked to review, write or optimise a Dockerfile for CI.
metadata:
  esz-fills: images
  version: 0.1.3
---

# ESZ image

The pipeline ends in a Docker image that was built from the checkout and answered a probe. For every image the
owner put in scope you settle three things: how it is built, whether that build is good enough, and how a run proves
that the image works. Read only: nothing is built before the owner accepted the diff.

## The builder

1. **Keep the project's own builder when it works.** A Dockerfile, Jib, the Spring Boot image goal, or a build
   profile that runs the project's Dockerfile already carries the project's knowledge. Use it in a mode that loads
   the image into the local Docker daemon and publishes nothing.
2. **Otherwise propose a Dockerfile** with a `.dockerignore`, built with `docker build`.
3. A build tool that builds an image proves neither that the required tests ran nor that anyone tested that image.
   The test checks and the smoke test prove that, so never count the builder's own test run as the test check
   unless `esz-checks` made that command the producer.

The build step must leave each image in the local daemon under the name the run gives it:
`"$ESZ_REGISTRY/NAME:$ESZ_TAG"`, where `NAME` is the image's name in the record. `$ESZ_PLATFORM` is the platform of
the daemon, for a builder that needs it. The helper then pushes the image into the disposable registry of the run
and tests it by digest. The step never pushes anywhere itself and needs no credential.

For a Dockerfile the step is `docker build --tag "$ESZ_REGISTRY/NAME:$ESZ_TAG" CONTEXT`. That leaves the image in
the local daemon with every builder. Add no flag that only Buildx knows (`--load`, `--push`, `--output`, several
platforms): the classic builder of an older Docker refuses them. If the project's own build needs Buildx or
BuildKit syntax, name that as a prerequisite in the proposal.

One command may build several images (a Maven reactor with an image profile). It is then the producer of each of
them: one step, named by every image it builds.

## The assessment

Judge the existing builder, or your proposed Dockerfile, on this short list, each point with a locator:

- **Base.** Which image, how it is pinned (tag or digest), whether it is maintained, and whether the final stage
  holds a runtime only (a JRE and not a JDK, no compiler, no package manager cache).
- **User.** Whether the process runs as a non-root user, and which paths it must write.
- **Layers.** Whether dependencies are in layers that change less often than the application, and whether a
  multi-stage build keeps build tools out of the final image.
- **Size.** What dominates the final image, as far as it can be read without building.
- **Context.** What is sent to the builder: a `.dockerignore`, secrets or the Git directory in the context, files
  copied that the image does not need.

Then give either an optimisation proposal or a reason, backed by what you read, to keep what exists. An improvement
is called **measured** only when both variants were built and passed the same smoke test; before that it is a
proposal and is labelled **unverified**. If the owner declined optimisation, report the findings and change nothing.

## The smoke test

Each image has its own smoke test: the pipeline starts the image by its resolved digest and probes it over HTTP.

- Choose a request that shows the application really started: a health endpoint or a page with known text. State
  the `port`, the `path`, the expected `status` and, where possible, text the answer `contains`.
- Give the runtime what it needs to start alone: `env` entries (`NAME=value`) and, if the default start command does
  not fit, a `command`. Raise `timeout_seconds` for a slow start.
- **A service that expects peers** (a configuration server, a registry, a database) is probed alone, under an
  isolated configuration that you state: the profile or environment that lets it start without them. If it cannot
  answer alone, say so. The owner then either accepts that this image's smoke test is not established, or leaves the
  image out of scope. The pipeline does not start peers together, and there is no probe for gRPC yet.

## What you return

One section of the proposal, `## Containerisation`, per image: the builder and why, the assessment, the proposal or
the reason to keep, the runtime needs, the smoke test with why that request shows a working application, what is
uncertain until the first run, and `Next action:`.

For the record `.esz/project.json`, one entry in `images` per image: `name` (lower-case, unique, the repository of
the image in the run's registry), `path` (the module or build context), `identified_by` (the locator), `builder`
(one sentence), `step` (the producing step) and `smoke` (`kind: "http"`, `port`, `path`, `status`, and optionally
`contains`, `timeout_seconds`, `env`, `command`, `note`). Give `esz-init` the build step: its name and the exact
command text. A proposed `Dockerfile` and `.dockerignore` are part of the diff.
