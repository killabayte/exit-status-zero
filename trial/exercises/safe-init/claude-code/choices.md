# The owner's choices for this repository

- Unit and image: the one application at the root. One image, named `minimal`.
- Requirement: "Every change ends in an image that answers on port 8080."
- The smoke test: GET / on port 8080 answers 200 and the body contains "hello from the esz fixture".
- Tests: the unit tests are mandatory.
- Analysis: compiling `app.py` with `python3 -m py_compile app.py` is advisory.
- SBOM of the final image: advisory.
- Image scan for vulnerabilities: off. "We do not want a scan in this pipeline."
- Flow: the mainline is `main`, pull requests are verified only. Versions come from tags of the form `vX.Y.Z`.
- Publication: none. The image stays in the disposable registry of the run.
- Keep the existing Dockerfile as it is.
