# Project card: spring-petclinic-microservices

Rendered by ci/esz/check.py 0.1.9 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**PASSED**, exit 0. Every mandatory check is established. Every image was built from this checkout and answered its smoke test.

- [observed] Revision: `927919840c9120e2bdef4b4b800a17cdbf2598fb`, clean tree
- [observed] Image `customers-service`: `sha256:9880d9c9629120dd754698df2b8ecc5e40931660cbe95bbfb30eedc5b3710921`, built from this checkout
- [observed] Image `vets-service`: `sha256:901c78e3a2709d12477f606af62ef996c84fbcd3779135e1fda25951edcd75fc`, built from this checkout
- [declined] Checks that are switched off: `image-scan`

## Identity

- [accepted] Unit: `spring-petclinic-microservices` at `.`, built with Maven 3.9.8 through ./mvnw, identified by pom.xml:18-27, the reactor whose modules spring-petclinic-customers-service and spring-petclinic-vets-service this pipeline builds
- [observed] Revision: `927919840c9120e2bdef4b4b800a17cdbf2598fb`, clean tree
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

- [accepted] Images in scope: 2 (`customers-service`, `vets-service`); units outside the accepted scope: 9
- [accepted] Image `customers-service`: from `spring-petclinic-customers-service`, identified by spring-petclinic-customers-service/pom.xml:117-129 and docker/Dockerfile; builder: the shared docker/Dockerfile, run by the Maven profile buildDocker (pom.xml:191-232), step "image-customers"
- [accepted] Smoke test of `customers-service`: HTTP GET on port 8081, path `/owners`, expects 200 and the text "2335 Independence La."; started with the environment `SPRING_PROFILES_ACTIVE=default`, `SPRING_CLOUD_CONFIG_ENABLED=false`, `EUREKA_CLIENT_ENABLED=false`, `SPRING_SQL_INIT_SCHEMALOCATIONS=classpath*:db/hsqldb/schema.sql`, `SPRING_SQL_INIT_DATALOCATIONS=classpath*:db/hsqldb/data.sql`, `SPRING_JPA_HIBERNATE_DDLAUTO=none`, `SERVER_PORT=8081` - probed alone, with settings from outside. Not verified: the docker profile that the image sets by itself, the configuration that the config server serves, the registration in Eureka, MySQL, tracing and Spring Boot Admin
- [observed] `customers-service`, built from this checkout: established - step "image-customers" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:06c0862a4cc72e9ff9e55811bfa3af303a7d6c72a875cc694556cbb282808540
- [observed] `customers-service`, runnable manifest: established - the registry of this run returned sha256:9880d9c9629120dd754698df2b8ecc5e40931660cbe95bbfb30eedc5b3710921
- [observed] `customers-service`, smoke test: established - GET :8081/owners answered 200 with the text "2335 Independence La." from sha256:9880d9c9629120dd754698df2b8ecc5e40931660cbe95bbfb30eedc5b3710921
- [observed] `customers-service`: the builder wrote an index, `sha256:06c0862a4cc72e9ff9e55811bfa3af303a7d6c72a875cc694556cbb282808540`; the manifest that runs on linux/arm64 is `sha256:9880d9c9629120dd754698df2b8ecc5e40931660cbe95bbfb30eedc5b3710921`
- [accepted] Image `vets-service`: from `spring-petclinic-vets-service`, identified by spring-petclinic-vets-service/pom.xml:131-143 and docker/Dockerfile; builder: the shared docker/Dockerfile, run by the Maven profile buildDocker (pom.xml:191-232), step "image-vets"
- [accepted] Smoke test of `vets-service`: HTTP GET on port 8083, path `/vets`, expects 200 and the text "dentistry"; started with the environment `SPRING_PROFILES_ACTIVE=default`, `SPRING_CLOUD_CONFIG_ENABLED=false`, `EUREKA_CLIENT_ENABLED=false`, `SPRING_SQL_INIT_SCHEMALOCATIONS=classpath*:db/hsqldb/schema.sql`, `SPRING_SQL_INIT_DATALOCATIONS=classpath*:db/hsqldb/data.sql`, `SPRING_JPA_HIBERNATE_DDLAUTO=none`, `SERVER_PORT=8083` - probed alone, with settings from outside. Not verified: the docker profile that the image sets by itself, the configuration that the config server serves, the registration in Eureka, MySQL, tracing and Spring Boot Admin. The cache of the profile production is off, as it is under the docker profile
- [observed] `vets-service`, built from this checkout: established - step "image-vets" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:f02c8db1ee5778fa227b30a6265ca23da7800282a6205420db561de80474dec7
- [observed] `vets-service`, runnable manifest: established - the registry of this run returned sha256:901c78e3a2709d12477f606af62ef996c84fbcd3779135e1fda25951edcd75fc
- [observed] `vets-service`, smoke test: established - GET :8083/vets answered 200 with the text "dentistry" from sha256:901c78e3a2709d12477f606af62ef996c84fbcd3779135e1fda25951edcd75fc
- [observed] `vets-service`: the builder wrote an index, `sha256:f02c8db1ee5778fa227b30a6265ca23da7800282a6205420db561de80474dec7`; the manifest that runs on linux/arm64 is `sha256:901c78e3a2709d12477f606af62ef996c84fbcd3779135e1fda25951edcd75fc`
- [accepted] Outside the accepted scope: `spring-petclinic-visits-service` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `spring-petclinic-genai-service` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `spring-petclinic-api-gateway` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `spring-petclinic-admin-server` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `spring-petclinic-config-server` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `spring-petclinic-discovery-server` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `charts/petclinic, the Helm chart and its workflows` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `docker/grafana, the image for Grafana` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `docker/prometheus, the image for Prometheus` - the owner: "These are not part of this pipeline"
- [declined] a change of docker/Dockerfile, or another Dockerfile: the owner: "No Dockerfile is added or changed."
- [declined] the buildpack images (profile buildImage): the owner: "These are not part of this pipeline"
- [declined] a run against MySQL: the owner: "These are not part of this pipeline"
- [declined] the start under Docker Compose: the owner: "These are not part of this pipeline"

## Tests and code quality

- [accepted] `service-tests` (test, mandatory): step "tests", scopes customers, vets
- [observed] `service-tests`: established - customers: 8 ran, 0 failed, 0 skipped; vets: 1 ran, 0 failed, 0 skipped
- [declined] an analysis of the pipeline's own: the owner: "the pipeline adds none of its own"
- [declined] coverage: the owner: "These are not part of this pipeline"
- [declined] the tests of the front end: the owner: "These are not part of this pipeline"

## Security evidence

- [accepted] `sbom-customers` (sbom, advisory): step "sbom-customers", image customers-service, scope final-image
- [observed] `sbom-customers`: established - names sha256:9880d9c9629120dd754698df2b8ecc5e40931660cbe95bbfb30eedc5b3710921, the runnable manifest of image customers-service (spdx)
- [accepted] `sbom-vets` (sbom, advisory): step "sbom-vets", image vets-service, scope final-image
- [observed] `sbom-vets`: established - names sha256:901c78e3a2709d12477f606af62ef996c84fbcd3779135e1fda25951edcd75fc, the runnable manifest of image vets-service (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: a signature and provenance, because nothing is published that could be signed
- [accepted] Not available: known vulnerabilities in the images, because the owner declined the scan
- [accepted] Not available: a reproducible base: docker/Dockerfile names eclipse-temurin:17 by a tag that moves; the SBOM lists what the image of this run contains
- [accepted] Not available: production readiness
- [accepted] Publication: none: the images stay in the disposable registry of the run, and nothing is deployed

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its images into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
