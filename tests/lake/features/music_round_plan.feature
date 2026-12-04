Feature: A music round runs beside the site's tests
  As the owner of RetroSpeedLab
  I want the lake to plan a music round on a surface of its own
  So that the games site serves its takes and players choose the music

  A music round counts game plays on the games site, not the website's visits, so it never queues behind a site
  test. The backend serves only the tests the plan marks as running.

  Scenario: An unplayed music round runs while the site runs its test
    Given the site test cta with 40 visits
    And the music round music_x_r1 that nobody has played yet
    When the lake plans the experiments
    Then cta is running on the site surface
    And music_x_r1 is running on the music surface
