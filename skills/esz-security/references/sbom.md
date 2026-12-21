# An SBOM of the tested image

The helper (`ci/esz/lib.sh`) starts a disposable registry for each run and, after `esz_image_digest NAME`, sets
`ESZ_IMAGE_DIGEST` to the runnable manifest of that image. `ESZ_REGISTRY_CONTAINER` is the registry's container.
A tool reaches that registry as `localhost:5000` from inside the registry's own network namespace, which works the
same on Linux runners and on Docker Desktop.

A step that the tests of the skills run against a real registry, with Syft pinned by digest:

```sh
esz_image_push NAME
esz_image_digest NAME
esz_smoke NAME
esz_step sbom-NAME 'docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/NAME@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/NAME.spdx.json'
```

- The step comes after the digest of its image was resolved, and before the next image is pushed, because
  `ESZ_IMAGE_DIGEST` always belongs to the image that was resolved last.
- The document names the image by that digest, which is what the checker compares.
- `--output cyclonedx-json` gives the other supported format.
- The same text stands in `steps` of `.esz/project.json`, character for character.
