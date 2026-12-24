Feature: Every article also lands on the RetroSpeedLab blog
  As the owner of RetroSpeedLab
  I want each approved article committed to www.retrospeedlab.com/blog as well
  So that the RetroSpeedLab post can become the canonical one for dev.to

  Scenario: The post, its images and its sitemap entry reach the suite before datenwissenschaften.com
    Given an approved article and a suite sitemap that lists the blog index
    When the publisher runs a round
    Then the suite gets the post, its 2 images and the sitemap in one commit
    And the suite commit comes before the datenwissenschaften commit
    And the sitemap lists the post once, right after the blog index

  Scenario: A retried commit does not list the post twice
    Given an approved article and a suite sitemap that already lists it
    When the publisher runs a round
    Then the sitemap lists the post once, right after the blog index

  Scenario: dev.to waits for the RetroSpeedLab post and names it canonical
    Given an approved article whose RetroSpeedLab post is deployed in the third round
    When the publisher runs two rounds
    Then dev.to has not got the article
    When the publisher runs a round
    Then dev.to's canonical link, cover and first-published line point to the RetroSpeedLab post

  Scenario: A commit GitHub refuses stops the article with GitHub's reason
    Given an approved article whose suite commit GitHub refuses by a branch rule
    When the publisher runs a round
    Then the article failed with "Changes must be made through a pull request."
