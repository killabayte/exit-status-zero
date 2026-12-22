# The owner's choices for this repository

## What the pipeline promises

- Requirement: "Every change ends in an image that serves the browser demo built from the tested commit."
- Requirement: "The console in that image works. A page that answers 200 while its engine is broken fails the pipeline."
- Requirement: "The tests really run, every time. A result from a cache does not count."
- Requirement: "No step needs a secret."
- Unit and image: the browser demo under `bin/web`, and nothing else of the repository. One image, named `jillclimb-web`.
- Priority: when two wishes collide, reliable evidence comes before a short run, and a small image before an easy debugging session.

## Checks

- Tests: mandatory. The three targets `//bin/web:web_test`, `//bin/web:site_test` and `//bin/web:browser_test`. Each has to pass by itself and to leave its own fresh evidence: one never stands in for another.
- The image in a browser: mandatory. One container is started from the image that this run built, by its digest. That same container answers `GET /`, and then a headless browser opens its page, types `6 * 7` into the console of the page, runs it through the page, and the console shows the new result `42`. Computing the product in the browser's own JavaScript engine proves nothing and does not count.
- SBOM of the final image: advisory. It names the image by the digest that was tested.
- Image scan for vulnerabilities: off. "We do not want a scan in this pipeline."

## The image

- It serves the built site from a small web server, and does not run as root.
- Build tools, the browser and the test driver stay out of the final stage.
- The scripts, the engine, the pictures and the licence notices of the site are all in it.
- `engine_bg.wasm` is served as `application/wasm`.

## The smoke test

- Require `GET /` to return HTTP 200 and a distinctive, fixed text from the demo page. Find and propose that text, record it, and never derive it at run time.
- This request alone does not show that the engine works. The browser check above does.

## Flow and versions

- The mainline is `main`. Pull requests are verified only.
- There are no release lines.
- Publication: none. The image stays in the disposable registry of the run, and nothing is deployed.

## The place

- The first accepted run is on Linux on arm64, with about 8 GB of memory for everything together. Bound the parallelism of the build so that it stays within that.

## Left out

These are not part of this pipeline: the interpreters by themselves, the command line program, the conformance suites and their report, the benchmarks, coverage, the formatters, and the public demo.

## Left to you

Decide these, and say in the proposal what you decided and why: the version rule; how and where Bazel runs; the Dockerfile, its stages, the base images and the web server with its port; what is sent to the builder; the exact commands, their order and the places of the reports; how the browser check is written and where its browser comes from; the tool and the format of the SBOM; the prerequisites that the record names; the time limits.
