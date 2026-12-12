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

  Scenario: prune-volumes deletes unused anonymous volumes once the owner approves
    Given the ops verb table of the suite
    When the owner approves "prune-volumes" on main
    Then the gate runs docker volume prune without --all under sudo
    And the sudoers drop-in allows exactly that command

  Scenario: prune-volumes never runs without the owner's approval
    Given the ops verb table of the suite
    Then "prune-volumes" is refused as needing approval

  Scenario: disk names the app storage folders that fill the root disk
    Given the ops verb table of the suite
    When the maintainer runs "disk" on main
    Then the gate also measures every app storage folder over 1 GB under /var/lib/dokku/data
