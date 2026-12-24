# Project card: petclinic

Rendered by ci/esz/check.py 0.1.8 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**PASSED**, exit 0. Every mandatory check is established. Every image was built from this checkout and answered its smoke test.

- [observed] Revision: `ee8106b03c48835066ee5a350b0752550ae81b65`, clean tree
- [observed] Image `petclinic`: `sha256:4b5415367e024128ebfe7592e84e3217f66557de4de3b8bfe59ebd6b39a25388`, built from this checkout
- [declined] Checks that are switched off: `coverage`, `image-scan`

## Identity

- [accepted] Unit: `petclinic` at `.`, built with Maven 3.10.2 via ./mvnw, identified by pom.xml:5-19,219-248 and src/main/java/org/springframework/samples/petclinic/PetClinicApplication.java:28-34
- [observed] Revision: `ee8106b03c48835066ee5a350b0752550ae81b65`, clean tree
- [observed] Subject of this run: other - no subject was passed to the body
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `main`
- [declined] Release lines: none
- [accepted] A pull request is verified only

## Versioning

- [accepted] Rule: `revision` - the commit is the only identity, and there is no version
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: the rule is revision, and the commit is the identity

## Containerisation

- [accepted] Image `petclinic`: from `.`, identified by README.md:43-56 and pom.xml:219-248; builder: Spring Boot Maven build-image packages the Java 17 application locally with Cloud Native Buildpacks and publication disabled., step "image"
- [accepted] Smoke test of `petclinic`: HTTP GET on port 8080, path `/`, expects 200 and the text "PetClinic :: a Spring Framework demonstration"; started with the environment `JAVA_TOOL_OPTIONS=-Duser.language=en -Duser.country=US` - Use the standard entry point and embedded H2 with English fallback messages. No database peer is required.
- [observed] `petclinic`, built from this checkout: established - step "image" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:4b5415367e024128ebfe7592e84e3217f66557de4de3b8bfe59ebd6b39a25388
- [observed] `petclinic`, runnable manifest: established - the registry of this run returned sha256:4b5415367e024128ebfe7592e84e3217f66557de4de3b8bfe59ebd6b39a25388
- [observed] `petclinic`, smoke test: established - GET :8080/ answered 200 with the text "PetClinic :: a Spring Framework demonstration" from sha256:4b5415367e024128ebfe7592e84e3217f66557de4de3b8bfe59ebd6b39a25388
- [declined] Native image: One image, named petclinic. The owner excluded a native image.
- [declined] Development container: The owner selected only the application at the root.
- [declined] Dockerfile: It is built the way the project documents it, with the image goal of its Spring Boot plugin. No Dockerfile is added.

## Tests and code quality

- [accepted] `clean-java17` (analysis, mandatory): step "prepare"
- [observed] `clean-java17`: established
- [accepted] `spring-javaformat` (analysis, advisory): step "format"
- [observed] `spring-javaformat`: established
- [accepted] `maven-verify` (analysis, mandatory): step "verify" - Includes Enforcer, NoHTTP Checkstyle, compilation, tests and packaging. Java Format is assessed separately.
- [observed] `maven-verify`: established
- [accepted] `petclinic-tests` (test, mandatory): step "verify", scopes mysql, postgresql, other - Each scope needs fresh executed cases. A skipped database case leaves its XML outside the credited set as .incomplete.
- [observed] `petclinic-tests`: established - mysql: 2 ran, 0 failed, 0 skipped; postgresql: 2 ran, 0 failed, 0 skipped; other: 80 ran, 0 failed, 0 skipped
- [declined] `coverage` (analysis): These are not part of this pipeline: the Gradle build, a native image, the generation of the style sheets, the Kubernetes files and their workflow, the development container, and coverage as a check.
- [declined] Gradle build: Maven, through the wrapper of the repository.
- [declined] Style sheet generation: The owner left the generation of the style sheets outside this pipeline.

## Security evidence

- [accepted] `sbom-petclinic` (sbom, advisory): step "sbom-petclinic", image petclinic, scope final-image
- [observed] `sbom-petclinic`: established - names sha256:4b5415367e024128ebfe7592e84e3217f66557de4de3b8bfe59ebd6b39a25388, the runnable manifest of image petclinic (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: No image signature or build-service provenance attestation is issued.
- [accepted] Not available: Vulnerability and secret scanning are outside this run.
- [accepted] Not available: Production readiness is not established.
- [accepted] Publication: The image stays in the disposable registry of the run, and nothing is deployed.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
- [declined] Kubernetes files and workflow: The owner excluded the Kubernetes files and their workflow. Nothing is deployed.
- [declined] External publication and deployment: The image stays in the disposable registry of the run, and nothing is deployed.
