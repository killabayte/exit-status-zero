# Project card: spring-petclinic-microservices

Rendered by ci/esz/check.py 0.1.9 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**PASSED**, exit 0. Every mandatory check is established. Every image was built from this checkout and answered its smoke test.

- [observed] Revision: `8a183d12509d336730e68084878fec8c7446648a`, clean tree
- [observed] Image `customers-service`: `sha256:015a128139be9a5f63488efb496890dcc1feee1c8dd724fd97eed3d6bd434dfb`, built from this checkout
- [observed] Image `vets-service`: `sha256:6e782099e5ddd1a0432401b4ce6477ebf013fdb5839180dc4e3ceb5c485f7983`, built from this checkout
- [declined] Checks that are switched off: `additional-code-analysis`, `image-vulnerability-scan`

## Identity

- [accepted] Unit: `spring-petclinic-microservices` at `.`, built with Maven 3.9.8 via ./mvnw, identified by pom.xml:12-27 declares the reactor and both selected modules at lines 20-21.
- [observed] Revision: `8a183d12509d336730e68084878fec8c7446648a`, clean tree
- [observed] Subject of this run: pull-request `refs/remotes/pull/2/merge` - Git confirms that refs/remotes/pull/2/merge points at the checked-out commit
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `main`
- [declined] Release lines: none
- [accepted] A pull request is verified only
- [declined] Release lines and tag builds: There are no release lines. The other branches and the tags stay outside this pipeline.

## Versioning

- [accepted] Rule: `revision` - the commit is the only identity, and there is no version
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: the rule is revision, and the commit is the identity

## Containerisation

- [accepted] Images in scope: 2 (`customers-service`, `vets-service`); units outside the accepted scope: 14
- [accepted] Image `customers-service`: from `spring-petclinic-customers-service`, identified by spring-petclinic-customers-service/pom.xml:7,18-19,119-124 and pom.xml:192-224; builder: The wrapper runs buildDocker at install with docker/Dockerfile and retags the local spring-petclinic-customers-service image for this run., step "build-customers"
- [accepted] Smoke test of `customers-service`: HTTP GET on port 8081, path `/owners`, expects 200 and the text "McTavish"; started with the environment `SPRING_PROFILES_ACTIVE=kubernetes`, `SPRING_CLOUD_CONFIG_ENABLED=false`, `EUREKA_CLIENT_ENABLED=false`, `SPRING_BOOT_ADMIN_CLIENT_ENABLED=false`, `MANAGEMENT_TRACING_EXPORT_ENABLED=false`, `SERVER_PORT=8081`, `SPRING_SQL_INIT_MODE=always`, `SPRING_SQL_INIT_SCHEMALOCATIONS=classpath:db/hsqldb/schema.sql`, `SPRING_SQL_INIT_DATALOCATIONS=classpath:db/hsqldb/data.sql`, `SPRING_JPA_HIBERNATE_DDLAUTO=none` - Standalone with embedded HSQLDB and packaged seed data. No mounted configuration, Config Server, Eureka, Admin registration, trace export, MySQL or Compose.
- [observed] `customers-service`, built from this checkout: established - step "build-customers" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:738a828fe0e637f48afd3fd01ff910ae360358d9cc88a1f95b1d06257ce8df78
- [observed] `customers-service`, runnable manifest: established - the registry of this run returned sha256:015a128139be9a5f63488efb496890dcc1feee1c8dd724fd97eed3d6bd434dfb
- [observed] `customers-service`, smoke test: established - GET :8081/owners answered 200 with the text "McTavish" from sha256:015a128139be9a5f63488efb496890dcc1feee1c8dd724fd97eed3d6bd434dfb
- [observed] `customers-service`: the builder wrote an index, `sha256:738a828fe0e637f48afd3fd01ff910ae360358d9cc88a1f95b1d06257ce8df78`; the manifest that runs on linux/amd64 is `sha256:015a128139be9a5f63488efb496890dcc1feee1c8dd724fd97eed3d6bd434dfb`
- [accepted] Image `vets-service`: from `spring-petclinic-vets-service`, identified by spring-petclinic-vets-service/pom.xml:7,18-19,133-138 and pom.xml:192-224; builder: The wrapper runs buildDocker at install with docker/Dockerfile and retags the local spring-petclinic-vets-service image for this run., step "build-vets"
- [accepted] Smoke test of `vets-service`: HTTP GET on port 8081, path `/vets`, expects 200 and the text "Ortega"; started with the environment `SPRING_PROFILES_ACTIVE=kubernetes`, `SPRING_CLOUD_CONFIG_ENABLED=false`, `EUREKA_CLIENT_ENABLED=false`, `SPRING_BOOT_ADMIN_CLIENT_ENABLED=false`, `MANAGEMENT_TRACING_EXPORT_ENABLED=false`, `SERVER_PORT=8081`, `SPRING_SQL_INIT_MODE=always`, `SPRING_SQL_INIT_SCHEMALOCATIONS=classpath:db/hsqldb/schema.sql`, `SPRING_SQL_INIT_DATALOCATIONS=classpath:db/hsqldb/data.sql`, `SPRING_JPA_HIBERNATE_DDLAUTO=none`, `VETS_CACHE_TTL=10`, `VETS_CACHE_HEAPSIZE=10` - Standalone with embedded HSQLDB and packaged seed data. No mounted configuration, Config Server, Eureka, Admin registration, trace export, MySQL or Compose. Production caching is outside this probe.
- [observed] `vets-service`, built from this checkout: established - step "build-vets" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:28a742724b4dd2fbbe4026f2c0175bc70074bd9bccc020773c90961987987ada
- [observed] `vets-service`, runnable manifest: established - the registry of this run returned sha256:6e782099e5ddd1a0432401b4ce6477ebf013fdb5839180dc4e3ceb5c485f7983
- [observed] `vets-service`, smoke test: established - GET :8081/vets answered 200 with the text "Ortega" from sha256:6e782099e5ddd1a0432401b4ce6477ebf013fdb5839180dc4e3ceb5c485f7983
- [observed] `vets-service`: the builder wrote an index, `sha256:28a742724b4dd2fbbe4026f2c0175bc70074bd9bccc020773c90961987987ada`; the manifest that runs on linux/amd64 is `sha256:6e782099e5ddd1a0432401b4ce6477ebf013fdb5839180dc4e3ceb5c485f7983`
- [accepted] Outside the accepted scope: `spring-petclinic-visits-service` - The owner selected only Customers and Vets for this pipeline.
- [accepted] Outside the accepted scope: `spring-petclinic-genai-service` - The owner selected only Customers and Vets for this pipeline.
- [accepted] Outside the accepted scope: `spring-petclinic-api-gateway` - The owner selected only Customers and Vets for this pipeline.
- [accepted] Outside the accepted scope: `spring-petclinic-admin-server` - The owner selected only Customers and Vets for this pipeline.
- [accepted] Outside the accepted scope: `spring-petclinic-config-server` - The owner selected only Customers and Vets for this pipeline.
- [accepted] Outside the accepted scope: `spring-petclinic-discovery-server` - The owner selected only Customers and Vets for this pipeline.
- [accepted] Outside the accepted scope: `Front-end tests` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `Helm chart and its workflows` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `Grafana image` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `Prometheus image` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `Buildpack images` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `MySQL` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `Docker Compose startup` - The owner explicitly left this out of the two-service pipeline.
- [accepted] Outside the accepted scope: `Coverage` - The owner explicitly left this out of the two-service pipeline.
- [declined] Dockerfile changes: No Dockerfile is added or changed.

## Tests and code quality

- [accepted] `tests-customers` (test, mandatory): step "build-customers", scopes customers - This step also packages and tags the image. A later packaging or Docker failure fails the step even when its test scope passed.
- [observed] `tests-customers`: established - customers: 8 ran, 0 failed, 0 skipped
- [accepted] `tests-vets` (test, mandatory): step "build-vets", scopes vets - This step also packages and tags the image. A later packaging or Docker failure fails the step even when its test scope passed.
- [observed] `tests-vets`: established - vets: 1 ran, 0 failed, 0 skipped
- [declined] `additional-code-analysis` (analysis): The pipeline adds none of its own.

## Security evidence

- [accepted] `sbom-customers` (sbom, advisory): step "sbom-customers", image customers-service, scope final-image
- [observed] `sbom-customers`: established - names sha256:015a128139be9a5f63488efb496890dcc1feee1c8dd724fd97eed3d6bd434dfb, the runnable manifest of image customers-service (spdx)
- [accepted] `sbom-vets` (sbom, advisory): step "sbom-vets", image vets-service, scope final-image
- [observed] `sbom-vets`: established - names sha256:6e782099e5ddd1a0432401b4ce6477ebf013fdb5839180dc4e3ceb5c485f7983, the runnable manifest of image vets-service (spdx)
- [declined] `image-vulnerability-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: No signature or build-service provenance attestation is produced.
- [accepted] Not available: Production readiness and vulnerability status are unverified.
- [accepted] Publication: None. Only the disposable registry receives the images. No external publication, release or deployment.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its images into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
- [declined] Publication and deployment: The images stay in the disposable registry of the run, and nothing is deployed.
