export RESTIC_REPOSITORY="rclone:dropbox:retro-speedlab-backups"
export RESTIC_PASSWORD_FILE="${BACKUP_DIR}/restic-password"
readonly HOST="home-lab"
readonly STAGING="{{FASTDATA_DIR}}/backups/staging"
readonly MONITORS="${BACKUP_DIR}/monitors.env"
readonly RESTORE_RESULT="${BACKUP_DIR}/.restore-test"

log() {
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*"
}
