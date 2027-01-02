#!/usr/bin/env bash
set -euo pipefail

# the runner builds offline on Kamado from Kura's wheelhouse; the lakehouse takes only Java and the Spark jars from it.
# The autodeploy runs this on Kura from the commit it ships: it adds what that commit pins and the folder lacks, and
# deletes nothing, so the deployed runner's older pins stay
readonly WHEELHOUSE="${WHEELHOUSE_DIR:?set WHEELHOUSE_DIR, the wheelhouse folder on Kura}"
readonly EXTRAS=(runner)
readonly MAVEN=https://repo1.maven.org/maven2
readonly JAVA=https://api.adoptium.net/v3/binary/version/jdk-21.0.13%2B9/linux/x64/jre/hotspot/normal/eclipse
readonly CLAUDE_CODE_REGISTRY=https://registry.npmjs.org/@anthropic-ai/claude-code-linux-x64/-
readonly PIP=pip==25.3
readonly PLATFORMS=(manylinux_2_28_x86_64 manylinux_2_27_x86_64 manylinux_2_25_x86_64 manylinux_2_18_x86_64
    manylinux2014_x86_64 manylinux_2_17_x86_64 manylinux_2_12_x86_64 manylinux_2_5_x86_64 linux_x86_64 any)
readonly BUILD_TOOLS=(setuptools==80.9.0 wheel==0.45.1 hatchling==1.27.0 editables==0.5)
SUITE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly SUITE
readonly LAKE="${SUITE}/deploy/lake"
readonly RUNNER_DOCKERFILE="${SUITE}/deploy/runner/Dockerfile"

shopt -s nocaseglob
downloads=0

# a pin is held as its wheel or its source archive, whose names may write - and . as _ and differ in case
held() {
    local name="${1%%==*}" version="${1#*==}" stem
    stem="${WHEELHOUSE}/${name//[-_.]/[-_.]}-${version}"
    compgen -G "${stem}-*.whl" >/dev/null || compgen -G "${stem}.tar.gz" >/dev/null || compgen -G "${stem}.zip" >/dev/null
}

download_pin() {
    local pin="$1" index=()
    echo "${pin}: fetching"
    downloads=$((downloads + 1))
    # a local version such as torch's +cpu exists only on the lock's own index, never on PyPI
    if [[ "${pin}" == *+* ]]; then
        [[ -n "${LOCAL_INDEX}" ]] || { echo "${pin}: the lock names no index for it" >&2; return 1; }
        index=(--index-url "${LOCAL_INDEX}")
    fi
    uvx --from "${PIP}" pip download --quiet --no-deps --only-binary=:all: --python-version 3.12 --implementation cp \
        "${PLATFORMS[@]/#/--platform=}" "${index[@]}" --dest "${WHEELHOUSE}" "${pin}" 2>/dev/null && return
    echo "${pin}: no wheel on PyPI, taking its source archive"
    uvx --from "${PIP}" pip download --quiet --no-deps --no-binary=:all: --dest "${WHEELHOUSE}" "${pin}" \
        || { echo "${pin}: could not be downloaded" >&2; return 1; }
}

# a file lands under its name only once complete and checked, so an interrupted download is fetched again next time
fetch_file() {
    local url="$1" file="$2" sum="$3"
    [[ ! -f "${file}" ]] || return 0
    echo "${file#"${WHEELHOUSE}/"}: fetching"
    downloads=$((downloads + 1))
    curl --fail --silent --show-error --location --output "${file}.part" "${url}"
    echo "${sum}  ${file}.part" | sha256sum --check --quiet
    mv "${file}.part" "${file}"
}

mkdir -p "${WHEELHOUSE}/spark-jars" "${WHEELHOUSE}/java"
exported="$(for extra in "${EXTRAS[@]}"; do
    uv export --project "${SUITE}" --frozen --no-dev --extra "${extra}" --no-emit-project --no-hashes --quiet \
        --emit-index-url
done)"
LOCAL_INDEX="$(sed -n 's/^--extra-index-url //p' <<<"${exported}" | head -1)"
readonly LOCAL_INDEX
# the wheelhouse serves Kamado's Linux build, so a pin for the other platforms is never installed there
pins="$(grep '==' <<<"${exported}" | grep -v "sys_platform != 'linux'" | sed 's/ ;.*//' | sort -u)"
while read -r pin; do
    held "${pin}" || download_pin "${pin}"
done <<<"${pins}"
missing_tools=()
for tool in "${BUILD_TOOLS[@]}"; do
    held "${tool}" || missing_tools+=("${tool}")
done
if ((${#missing_tools[@]})); then
    echo "${missing_tools[*]}: fetching"
    downloads=$((downloads + 1))
    uvx --python 3.12 --from "${PIP}" pip download --quiet --only-binary=:all: --dest "${WHEELHOUSE}" "${missing_tools[@]}"
fi
while read -r sum group artifact version; do
    jar="${artifact}-${version}.jar"
    fetch_file "${MAVEN}/${group//.//}/${artifact}/${version}/${jar}" "${WHEELHOUSE}/spark-jars/${jar}" "${sum}"
done <"${LAKE}/jars.lock"
read -r java_sum java_file <"${LAKE}/java.lock"
fetch_file "${JAVA}" "${WHEELHOUSE}/java/${java_file}" "${java_sum}"
claude_code="$(sed -n 's/^ARG CLAUDE_CODE=//p' "${RUNNER_DOCKERFILE}")"
claude_code_sum="$(sed -n 's/^ARG CLAUDE_CODE_SHA256=//p' "${RUNNER_DOCKERFILE}")"
[[ -n "${claude_code}" && -n "${claude_code_sum}" ]] || { echo "${RUNNER_DOCKERFILE} pins no Claude Code" >&2; exit 1; }
fetch_file "${CLAUDE_CODE_REGISTRY}/${claude_code}" "${WHEELHOUSE}/${claude_code}" "${claude_code_sum}"
echo "$(wc -l <<<"${pins}") pins, ${downloads} downloads"
