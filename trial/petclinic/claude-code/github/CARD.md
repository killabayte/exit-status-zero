# Project card: spring-petclinic

Rendered by ci/esz/check.py 0.1.6 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**PASSED**, exit 0. Every mandatory check is established. Every image was built from this checkout and answered its smoke test.

- [observed] Revision: `d1c97710c8004e5c447a77bb50d292c40f081ba0`, clean tree
- [observed] Image `petclinic`: `sha256:13385b91ad4b13882fc543bafe82d6e1039d79fc0325b8e6db01d212a3ba29b4`, built from this checkout
- [declined] Checks that are switched off: `image-scan`, `coverage`

## Identity

- [accepted] Unit: `spring-petclinic` at `.`, built with Maven 3.10.2 through ./mvnw, identified by pom.xml:5-13, one module with Spring Boot 4.2.0; .mvn/wrapper/maven-wrapper.properties:3
- [observed] Revision: `d1c97710c8004e5c447a77bb50d292c40f081ba0`, clean tree
- [observed] Subject of this run: pull-request `refs/remotes/pull/1/merge` - Git confirms that refs/remotes/pull/1/merge points at the checked-out commit
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `main`
- [declined] Release lines: none
- [accepted] A pull request is verified only
- [declined] release lines: The owner: "There are no release lines. The other branches and the one tag stay outside this pipeline."

## Versioning

- [accepted] Rule: `revision` - the commit is the only identity, and there is no version
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: the rule is revision, and the commit is the identity

## Containerisation

- [accepted] Images in scope: 1 (`petclinic`); units outside the accepted scope: 5
- [accepted] Image `petclinic`: from `.`, identified by pom.xml:219-248 and README.md:43-49; builder: the build-image goal of the Spring Boot Maven plugin 4.2.0 with its default Paketo builder, step "image"
- [accepted] Smoke test of `petclinic`: HTTP GET on port 8080, path `/`, expects 200 and the text "PetClinic :: a Spring Framework demonstration" - The title of the start page (messages.properties:35, layout.html:12). The image starts alone with its built-in H2 database.
- [observed] `petclinic`, built from this checkout: established - step "image" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:13385b91ad4b13882fc543bafe82d6e1039d79fc0325b8e6db01d212a3ba29b4
- [observed] `petclinic`, runnable manifest: established - the registry of this run returned sha256:13385b91ad4b13882fc543bafe82d6e1039d79fc0325b8e6db01d212a3ba29b4
- [observed] `petclinic`, smoke test: established - GET :8080/ answered 200 with the text "PetClinic :: a Spring Framework demonstration" from sha256:13385b91ad4b13882fc543bafe82d6e1039d79fc0325b8e6db01d212a3ba29b4
- [accepted] Outside the accepted scope: `the Gradle build of the same application (build.gradle)` - The owner: "These are not part of this pipeline".
- [accepted] Outside the accepted scope: `a native image` - The owner: "These are not part of this pipeline".
- [accepted] Outside the accepted scope: `the generation of the style sheets (Maven profile css)` - The owner: "These are not part of this pipeline".
- [accepted] Outside the accepted scope: `the Kubernetes files and their workflow (k8s/)` - The owner: "These are not part of this pipeline".
- [accepted] Outside the accepted scope: `the development container (.devcontainer/)` - The owner: "These are not part of this pipeline".
- [declined] a Dockerfile: The owner: "No Dockerfile is added."

## Tests and code quality

- [accepted] `java-17` (analysis, mandatory): step "java-17"
- [observed] `java-17`: established
- [accepted] `project-rules` (analysis, mandatory): step "project-rules" - The checks other than the formatter that stop the project's own build before it compiles. Compilation itself is part of every test step.
- [observed] `project-rules`: established
- [accepted] `format` (analysis, advisory): step "format"
- [observed] `format`: established
- [accepted] `tests-rest` (test, mandatory): step "test-rest", scopes rest - Every test of ./mvnw test that is not in one of the two database classes. They use the built-in H2 database or none.
- [observed] `tests-rest`: established - rest: 80 ran, 0 failed, 0 skipped
- [accepted] `tests-mysql` (test, mandatory): step "test-mysql", scopes mysql - MySqlIntegrationTests alone. A skipped case fails the step.
- [observed] `tests-mysql`: established - mysql: 2 ran, 0 failed, 0 skipped
- [accepted] `tests-postgres` (test, mandatory): step "test-postgres", scopes postgres - PostgresIntegrationTests alone. A skipped case fails the step.
- [observed] `tests-postgres`: established - postgres: 2 ran, 0 failed, 0 skipped
- [declined] `coverage` (analysis): Left out by the owner: "coverage as a check" is not part of this pipeline.

## Security evidence

- [accepted] `sbom-petclinic` (sbom, advisory): step "sbom-petclinic", image petclinic, scope final-image
- [observed] `sbom-petclinic`: established - names sha256:13385b91ad4b13882fc543bafe82d6e1039d79fc0325b8e6db01d212a3ba29b4, the runnable manifest of image petclinic (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: A vulnerability result: the owner declined the image scan.
- [accepted] Not available: A signature or a provenance attestation: nothing is published that could be signed.
- [accepted] Not available: Production readiness: the pipeline does not establish it.
- [accepted] Publication: None. The image stays in the disposable registry of the run, and nothing is deployed.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
- [declined] publication and deployment: The owner: "Publication: none."
