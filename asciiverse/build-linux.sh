#!/bin/sh
# build.sh in PyPA's manylinux_2_28 container (AlmaLinux 8, glibc 2.28), so that
# the result runs on every distribution since 2018. Needs docker.
set -eu
cd "$(dirname "$0")/.."
arch=$(uname -m)
docker run --rm -v "$PWD":/src -w /src -e MODE="${MODE:-standalone}" -e JOBS="${JOBS:-0}" -e OWNER="$(id -u):$(id -g)" \
  ${DOCKER_ARGS:-} "quay.io/pypa/manylinux_2_28_$arch:2026.12.26-1" sh -c '
    # Nuitka links Python itself statically, from these
    tar -xJf /opt/_internal/static-libs-for-embedding-only.tar.xz -C /opt/_internal
    status=0
    PYTHON=/opt/python/cp313-cp313/bin/python sh asciiverse/build.sh || status=$?
    chown -R "$OWNER" build out 2>/dev/null
    exit $status'
