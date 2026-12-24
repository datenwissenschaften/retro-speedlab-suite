#!/usr/bin/env bash
set -euo pipefail

# the runner builds offline on Kamado; the lakehouse on Kura takes only Java and the Spark jars from here
readonly DATA="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly RUNNER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of Kamado, the GPU server}"
readonly WHEELHOUSE="${WHEELHOUSE_DIR:?set WHEELHOUSE_DIR, the wheelhouse folder on Kura and Kamado}"
readonly EXTRAS=(runner)
readonly MAVEN=https://repo1.maven.org/maven2
readonly JAVA=https://api.adoptium.net/v3/binary/version/jdk-21.0.13%2B9/linux/x64/jre/hotspot/normal/eclipse
readonly CLAUDE_CODE=https://registry.npmjs.org/@anthropic-ai/claude-code-linux-x64/-/claude-code-linux-x64-2.1.316.tgz
readonly PLATFORMS=(manylinux_2_28_x86_64 manylinux_2_27_x86_64 manylinux_2_25_x86_64 manylinux_2_18_x86_64
    manylinux2014_x86_64 manylinux_2_17_x86_64 manylinux_2_12_x86_64 manylinux_2_5_x86_64 linux_x86_64 any)
readonly BUILD_TOOLS=(setuptools==80.9.0 wheel==0.45.1 hatchling==1.27.0 editables==0.5)
SUITE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly SUITE
readonly LAKE="${SUITE}/deploy/lake"

wheels="${HOME}/.cache/retro-speedlab-wheelhouse"
pins="$(mktemp)"
trap 'rm -f "${pins}"' EXIT
mkdir -p "${wheels}/spark-jars" "${wheels}/java"
for extra in "${EXTRAS[@]}"; do
    uv export --project "${SUITE}" --frozen --no-dev --extra "${extra}" --no-emit-project --no-hashes --quiet
done | grep '==' | sed 's/ ;.*//' | sort -u >"${pins}"
while read -r pin; do
    if ! uvx --from pip==25.3 pip download --quiet --no-deps --only-binary=:all: --python-version 3.12 --implementation cp \
        "${PLATFORMS[@]/#/--platform=}" --dest "${wheels}" "${pin}" 2>/dev/null; then
        echo "${pin}: no wheel on PyPI, taking its source archive"
        uvx --from pip==25.3 pip download --quiet --no-deps --no-binary=:all: --dest "${wheels}" "${pin}"
    fi
done <"${pins}"
uvx --python 3.12 --from pip==25.3 pip download --quiet --only-binary=:all: --dest "${wheels}" "${BUILD_TOOLS[@]}"
while read -r sum group artifact version; do
    jar="${artifact}-${version}.jar"
    curl --fail --silent --show-error --location --output "${wheels}/spark-jars/${jar}" \
        "${MAVEN}/${group//.//}/${artifact}/${version}/${jar}"
    echo "${sum}  ${wheels}/spark-jars/${jar}" | sha256sum --check --quiet
done <"${LAKE}/jars.lock"
read -r java_sum java_file <"${LAKE}/java.lock"
# a cached Java that matches its pin needs no download, so an Adoptium outage does not block the refresh
if ! echo "${java_sum}  ${wheels}/java/${java_file}" | sha256sum --check --quiet 2>/dev/null; then
    curl --fail --silent --show-error --location --output "${wheels}/java/${java_file}" "${JAVA}"
    echo "${java_sum}  ${wheels}/java/${java_file}" | sha256sum --check --quiet
fi
curl --fail --silent --show-error --location --output "${wheels}/$(basename "${CLAUDE_CODE}")" "${CLAUDE_CODE}"
rsync --archive --partial --whole-file "${wheels}/" "${RUNNER}:${WHEELHOUSE}/"
rsync --archive --partial --whole-file --include 'java/***' --include 'spark-jars/***' --exclude '*'     "${wheels}/" "${DATA}:${WHEELHOUSE}/"
