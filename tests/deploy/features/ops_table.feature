Feature: The ops gate trims young build cache when a deploy wave fills Main's disk
  Every deploy adds gigabytes of build cache younger than a day, which prune-builder cannot reach.

  Scenario: cap-builder trims the build cache to a fixed size, however young it is
    Given the ops verb table of the suite
    When the maintainer runs "cap-builder 4GB" on main
    Then the gate runs docker builder prune with --keep-storage 4GB under sudo
    And it counts as one repair
    And the sudoers drop-in allows exactly the sizes 2GB and 4GB

  Scenario: cap-builder refuses any other size
    Given the ops verb table of the suite
    Then "cap-builder 0" is refused as not a valid cache_size

  Scenario: The maintainer vacuums the journal on its own, without the owner's signature
    Given the ops verb table of the suite
    When the maintainer runs "vacuum-journal 500M" on main
    Then the gate runs journalctl --vacuum-size=500M under sudo
    And it counts as one guarded repair

  Scenario: Guarded repairs stop at their own hourly limit
    Given the ops verb table of the suite
    When the maintainer runs "retire" on main 3 times
    Then "retire" is refused as over the guarded-repairs limit

  Scenario: Restarting Bugsink still refuses the maintainer itself
    Given the ops verb table of the suite
    Then "restart-guarded retro-speedlab-maintainer" is refused as not a valid guarded
    And "restart retro-speedlab-maintainer" is refused as not a valid restartable

  Scenario: No verb waits for the owner and none deletes volumes
    Given the ops verb table of the suite
    Then no verb is of the approval class
    And no verb runs docker volume prune

  Scenario: disk names the app storage folders that fill the root disk
    Given the ops verb table of the suite
    When the maintainer runs "disk" on main
    Then the gate also measures every app storage folder over 1 GB under /var/lib/dokku/data

  Scenario: The maintainer's app verbs reach only RetroSpeedLab's apps
    Given the ops verb table of the suite
    Then sudo lets the app verbs reach retro-speedlab-backend, retro-speedlab-lakehouse, bugs, tracking and uptime
    And sudo keeps the app verbs from shop-api, blog-redirect, website and retro-speedlab

  Scenario: start-unit starts a stopped core unit, and systemctl does nothing else
    Given the ops verb table of the suite
    When the maintainer runs "start-unit nginx" on main
    Then the gate runs systemctl start nginx under sudo
    And it counts as one repair
    And sudo lets systemctl only start nginx, docker, containerd, cron, dokku-event-listener and systemd-resolved
    And the journal verb reads every unit start-unit starts

  Scenario: start-unit refuses any unit outside the core
    Given the ops verb table of the suite
    Then "start-unit ssh" is refused as not a valid core_unit
