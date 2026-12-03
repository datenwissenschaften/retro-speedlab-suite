#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly HOME_LAB="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly MAIN="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly DOKKU_HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"
readonly APP=retro-speedlab-maintainer
readonly MAINTAINER_UID=10001
readonly KEYS="${SPEEDLAB_DIR:?set SPEEDLAB_DIR, the Home Lab folder of the autodeploy, the clones and the maintainer}/maintainer-ops"
readonly MOUNT=/ops
readonly MAIN_DOKKU=dokku
readonly BACKEND=retro-speedlab-backend
readonly OPS_GATE=ops-gate==0.1.0
readonly APPROVALS_URL='https://api.retrospeedlab.com/maintainer/ops-approvals/{host}'

address() {
    ssh -G "$1" | awk '$1 == "hostname" { print $2 }'
}

prepare_keys() {
    ssh "${HOME_LAB}" sudo --non-interactive bash -s -- "${KEYS}" "${MAINTAINER_UID}" <<'REMOTE'
set -euo pipefail
keys=$1 owner=$2
install --directory --mode=0700 --owner="${owner}" --group="${owner}" "${keys}"
test -f "${keys}/id_ed25519" || ssh-keygen -q -t ed25519 -N "" -C maintainer-ops -f "${keys}/id_ed25519"
rm --force "${keys}/approval.key"
if [ -f "${keys}/backend.pub" ]; then mv "${keys}/backend.pub" "${keys}/approver.pub"; fi
chown "${owner}:${owner}" "${keys}"/*
chmod 0600 "${keys}/id_ed25519"
REMOTE
}

signing_key() {
    if grep --quiet '^OPS_SIGNING_KEY$' <<< "$(ssh "${MAIN_DOKKU}" config:keys "${BACKEND}")"; then
        ssh "${HOME_LAB}" sudo --non-interactive test -s "${KEYS}/approver.pub"
        return
    fi
    ssh "${MAIN}" bash -s -- "${BACKEND}" <<'REMOTE' | write_keys_file approver.pub
set -euo pipefail
seed=$(openssl rand -hex 32)
sudo --non-interactive dokku config:set --no-restart "$1" OPS_SIGNING_KEY="${seed}" > /dev/null
python3 -I -c 'import sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
seed = bytes.fromhex(sys.stdin.read())
print(Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes_raw().hex())' <<< "${seed}"
REMOTE
}

write_keys_file() {
    ssh "${HOME_LAB}" sudo --non-interactive install --mode=0600 --owner="${MAINTAINER_UID}" \
        --group="${MAINTAINER_UID}" /dev/stdin "${KEYS}/$1"
}

client_config() {
    printf 'Host main\n    HostName %s\nHost home-lab\n    HostName %s\n' "$(address "${MAIN}")" "$(address "${HOME_LAB}")"
    printf 'Host *\n    User maintainer-ops\n    IdentityFile %s/id_ed25519\n    IdentitiesOnly yes\n' "${MOUNT}"
    printf '    UserKnownHostsFile %s/known_hosts\n    StrictHostKeyChecking yes\n    BatchMode yes\n' "${MOUNT}"
    printf '    ConnectTimeout 20\n    LogLevel ERROR\n'
}

known_hosts() {
    for server in "${MAIN}" "${HOME_LAB}"; do
        ssh-keygen -F "$(address "${server}")" | grep --invert-match '^#'
    done
}

install_gate() {
    local server=$1 name=$2 stage
    stage=$(ssh "${server}" mktemp --directory)
    scp -q "${HERE}/verbs.toml" "${HERE}/ops-updater.service" "${HERE}/ops-updater.timer" "${server}:${stage}/"
    ssh "${HOME_LAB}" sudo --non-interactive cat "${KEYS}/approver.pub" | ssh "${server}" "cat > ${stage}/approver.pub"
    ssh "${server}" sudo --non-interactive bash -s -- \
        "$(printf '%q ' "${name}" "${stage}" "$(public_key)" "${OPS_GATE}" "${APPROVALS_URL}")" <<'REMOTE'
set -euo pipefail
name=$1 stage=$2 key=$3 package=$4 approvals=$5
user=maintainer-ops
test -x /opt/ops-gate/bin/pip || python3 -m venv /opt/ops-gate
/opt/ops-gate/bin/pip install --quiet --disable-pip-version-check "${package}"
ln --symbolic --force --no-dereference /opt/ops-gate/bin/ops-gate /usr/local/bin/ops-gate
id -u "${user}" > /dev/null 2>&1 || useradd --system --create-home --shell /bin/sh "${user}"
usermod --password '*' "${user}"
home=$(getent passwd "${user}" | cut -d: -f6)
/usr/local/bin/ops-gate sudoers "${stage}/verbs.toml" > "${stage}/sudoers"
visudo --check --file="${stage}/sudoers"
install --directory --mode=0750 --owner=root --group="${user}" /etc/ops-gate
install --mode=0640 --owner=root --group="${user}" "${stage}/verbs.toml" /etc/ops-gate/verbs.toml
printf '%s\n' "${name}" > "${stage}/host"
install --mode=0640 --owner=root --group="${user}" "${stage}/host" /etc/ops-gate/host
install --mode=0644 --owner=root --group=root "${stage}/approver.pub" /etc/ops-gate/approver.pub
printf '%s\n' "${approvals}" > "${stage}/approvals-url"
install --mode=0644 --owner=root --group=root "${stage}/approvals-url" /etc/ops-gate/approvals-url
rm --force /etc/ops-gate/approval.key /etc/ops-gate/backend.pub /usr/local/bin/ops-updater
install --mode=0440 --owner=root --group=root "${stage}/sudoers" /etc/sudoers.d/maintainer-ops
install --directory --mode=0700 --owner="${user}" --group="${user}" /var/lib/ops-gate
if [ ! -f /var/lib/ops-gate/state.json ]; then
    printf '{"calls": {}, "used": {}}' > "${stage}/state.json"
    install --mode=0600 --owner="${user}" --group="${user}" "${stage}/state.json" /var/lib/ops-gate/state.json
fi
install --directory --mode=0755 --owner=root --group=root "${home}/.ssh"
printf 'restrict,command="/usr/local/bin/ops-gate serve" %s\n' "${key}" > "${stage}/authorized_keys"
install --mode=0644 --owner=root --group=root "${stage}/authorized_keys" "${home}/.ssh/authorized_keys"
if grep --quiet '^allowusers ' <<< "$(sshd -T)"; then
    printf 'AllowUsers %s\n' "${user}" > /etc/ssh/sshd_config.d/maintainer-ops.conf
    if ! sshd -t || ! grep --quiet "^allowusers ${SUDO_USER}$" <<< "$(sshd -T)"; then
        rm /etc/ssh/sshd_config.d/maintainer-ops.conf
        echo "sshd would not keep ${SUDO_USER} allowed, so maintainer-ops is not added to AllowUsers" >&2
        exit 1
    fi
    systemctl reload ssh
fi
install --directory --mode=0700 --owner=root --group=root /var/lib/ops-updater
if [ ! -f /var/lib/ops-updater/used.json ]; then
    printf '{}' > "${stage}/used.json"
    install --mode=0600 --owner=root --group=root "${stage}/used.json" /var/lib/ops-updater/used.json
fi
install --mode=0644 --owner=root --group=root "${stage}/ops-updater.service" "${stage}/ops-updater.timer" \
    /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now ops-updater.timer
rm --recursive --force "${stage}"
REMOTE
}

public_key() {
    ssh "${HOME_LAB}" sudo --non-interactive cat "${KEYS}/id_ed25519.pub"
}

mount_keys() {
    if ! grep --quiet ":${MOUNT}" <<< "$(ssh "${DOKKU_HOST}" storage:list "${APP}")"; then
        ssh "${DOKKU_HOST}" storage:mount "${APP}" "${KEYS}:${MOUNT}:ro"
    fi
}

prepare_keys
signing_key
client_config | write_keys_file ssh_config
known_hosts | write_keys_file known_hosts
install_gate "${MAIN}" main
install_gate "${HOME_LAB}" home-lab
mount_keys
echo "The ops gate and its updater are installed on main and home-lab."
