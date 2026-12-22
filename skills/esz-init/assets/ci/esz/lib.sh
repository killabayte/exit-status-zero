# ESZ assets 0.1.5 - the helper of ci/verify. POSIX shell, sourced by ci/verify.
# Copied into ci/esz/ by esz-init. It runs the steps and records what ran;
# ci/esz/check.py judges the records. Nothing here reads a variable of a CI system.
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Jaroslav Konstanntine Kostiannicus. The license is in ci/esz/LICENSE.

ESZ_OUT=ci-out
# What the helper sets is never inherited from the caller.
ESZ_REGISTRY='' ESZ_REGISTRY_CONTAINER='' ESZ_TAG='' ESZ_PLATFORM='' ESZ_IMAGE_DIGEST=''
export ESZ_REGISTRY ESZ_REGISTRY_CONTAINER ESZ_TAG ESZ_PLATFORM ESZ_IMAGE_DIGEST

# Start a run: an empty ci-out/, a valid record, and the checker at every exit.
esz_begin() {
  rm -rf "$ESZ_OUT" && mkdir -p "$ESZ_OUT/steps" "$ESZ_OUT/reports" || exit 2
  printf '*\n' > "$ESZ_OUT/.gitignore"
  ESZ_FINISHED=
  trap 'esz_exit' EXIT
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
  python3 ci/esz/check.py begin || exit 2
}

# esz_step NAME 'COMMAND': run one producer and record its command, exit status and log.
# COMMAND is the exact text that .esz/project.json holds for the step of that name.
# The checker looks before and after the command at the reports and the images that this
# step is the producer of, so that what another command writes later is not credited to it.
esz_step() {
  case ${1:-} in
    '' | *[!a-z0-9-]*) esz_problem "esz_step: \"${1:-}\" is not a step name"; return 2 ;;
  esac
  esz_dir=$ESZ_OUT/steps/$1
  if [ -e "$esz_dir" ]; then
    esz_problem "step $1 ran twice"
    return 2
  fi
  mkdir -p "$esz_dir" || return 2
  printf '%s\n' "$1" >> "$ESZ_OUT/steps/order"
  printf '%s' "$2" > "$esz_dir/command"
  python3 ci/esz/check.py observe before "$1" || printf 'esz: step %s is credited with nothing\n' "$1" >&2
  date +%s > "$esz_dir/started"
  printf '==> esz step %s\n' "$1"
  { sh -c "$2" 2>&1; printf '%s\n' "$?" > "$esz_dir/exit"; } | tee "$esz_dir/log.txt"
  date +%s > "$esz_dir/finished"
  python3 ci/esz/check.py observe after "$1" || printf 'esz: step %s is credited with nothing\n' "$1" >&2
  esz_status=$(cat "$esz_dir/exit" 2>/dev/null) || esz_status=125
  printf '==> esz step %s exited %s\n' "$1" "$esz_status"
  return "$esz_status"
}

# Start the disposable local registry of this run. Sets ESZ_REGISTRY, ESZ_TAG, ESZ_PLATFORM (the
# platform of the daemon) and ESZ_REGISTRY_CONTAINER. The build step tags every image of the
# record as "$ESZ_REGISTRY/NAME:$ESZ_TAG", where NAME is the name of that image in the record.
esz_registry() {
  python3 ci/esz/check.py registry || return 1
  ESZ_REGISTRY=$(cat "$ESZ_OUT/registry/address")
  ESZ_REGISTRY_CONTAINER=$(cat "$ESZ_OUT/registry/container")
  ESZ_TAG=$(cat "$ESZ_OUT/registry/tag")
  ESZ_PLATFORM=$(cat "$ESZ_OUT/registry/platform")
  export ESZ_REGISTRY ESZ_REGISTRY_CONTAINER ESZ_TAG ESZ_PLATFORM
}

# esz_image_push NAME: push the image that the build step left in the local daemon into the
# disposable registry.
esz_image_push() {
  python3 ci/esz/check.py push "${1:-}"
}

# esz_image_digest NAME: resolve the runnable manifest of the pushed image from the registry.
# Sets ESZ_IMAGE_DIGEST, which is empty after a failure and never holds the digest of another image.
esz_image_digest() {
  ESZ_IMAGE_DIGEST=
  export ESZ_IMAGE_DIGEST
  python3 ci/esz/check.py digest "${1:-}" && ESZ_IMAGE_DIGEST=$(cat "$ESZ_OUT/images/$1/manifest")
  [ -n "$ESZ_IMAGE_DIGEST" ]
}

# esz_smoke NAME: run the resolved digest of that image and probe it as .esz/project.json declares.
esz_smoke() {
  python3 ci/esz/check.py smoke "${1:-}"
}

# Judge the run, write ci-out/result.json and ci-out/CARD.md, and exit with the verdict.
esz_finish() {
  ESZ_FINISHED=1
  python3 ci/esz/check.py finish
  exit "$?"
}

esz_problem() {
  printf 'esz: %s\n' "$1" >&2
  printf '%s\n' "$1" >> "$ESZ_OUT/errors.txt"
}

# The body ended without esz_finish: judge what there is, and never report success.
esz_exit() {
  [ -n "$ESZ_FINISHED" ] && return
  ESZ_FINISHED=1
  python3 ci/esz/check.py finish --aborted
  exit "$?"
}
