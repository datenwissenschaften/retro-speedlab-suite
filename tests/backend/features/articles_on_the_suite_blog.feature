Feature: Every article also lands on the RetroSpeedLab blog
  As the owner of RetroSpeedLab
  I want each approved article proposed to www.retrospeedlab.com/blog as a pull request
  So that the RetroSpeedLab post ships through the suite's checks and becomes the canonical one for dev.to

  The suite's main takes changes only through pull requests with green checks; the steward merges them.
  The error is the plain reason the owner reads in their channel; the log and Bugsink keep the error itself.

  Scenario: The post, its images and its sitemap entry reach the suite in one pull request before datenwissenschaften.com
    Given an approved article and a suite sitemap that lists the blog index
    When the publisher runs a round
    Then the suite gets the post, its 2 images and the sitemap in one commit on main's head
    And that commit starts the branch blog/small-files-slow-uplink and one pull request asks to merge it into main
    And the suite pull request comes before the datenwissenschaften commit
    And the sitemap lists the post once, right after the blog index

  Scenario: A retried commit does not list the post twice
    Given an approved article and a suite sitemap that already lists it
    When the publisher runs a round
    Then the sitemap lists the post once, right after the blog index

  Scenario Outline: A retry reuses what the last round left on the suite
    Given an approved article whose suite already has <left>
    When the publisher runs a round
    Then the suite gets 0 commits, 0 branches and <pulls> new pull requests

    Examples:
      | left                              | pulls |
      | its branch without a pull request | 1     |
      | its open pull request             | 0     |

  Scenario Outline: The wait for www starts when the pull request merges
    Given an article approved two hours ago whose suite pull request <pull>
    When the publisher runs a round
    Then the article is <status> and its error is <error>

    Examples:
      | pull                       | status   | error                      |
      | is still open              | approved | none                       |
      | merged 31 minutes ago      | approved | none                       |
      | merged 90 minutes ago      | failed   | the missed deploy          |
      | was closed without merging | failed   | the closed pull request    |

  Scenario: A token the suite refuses stops the article with a plain reason for the owner
    Given an approved article and a suite that refuses the token
    When the publisher runs a round
    Then the article is failed and its error is GitHub's refusal
    And datenwissenschaften.com has not got the post

  Scenario: A step GitHub refuses as unprocessable tells the owner plainly and logs GitHub's reason
    Given an approved article whose suite branch GitHub refuses by a branch rule
    When the publisher runs a round
    Then the article is failed and its error is GitHub's refusal
    And the log keeps GitHub's reason
    And datenwissenschaften.com has not got the post

  Scenario: dev.to waits for the RetroSpeedLab post and names it canonical
    Given an approved article whose RetroSpeedLab post is deployed in the third round
    When the publisher runs two rounds
    Then dev.to has not got the article
    When the publisher runs a round
    Then dev.to's canonical link, cover and first-published line point to the RetroSpeedLab post
