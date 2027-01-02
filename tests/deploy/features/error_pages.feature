Feature: My error pages survive Dokku updates
  Dokku's package copies its stock error pages over mine on every update, so each server keeps my pages
  and puts them back whenever the package manager has run.

  Scenario: The setup gives every named server my pages and the hook that restores them
    When the setup installs the error pages on two servers
    Then each server keeps my 400, 404, 500 and 502 pages next to the restore script
    And each server runs the restore script after every package manager run
    And each server restored the pages once during the setup

  Scenario: A Dokku update that brought back the stock pages is undone
    Given a server that kept my pages and whose Dokku update wrote its stock pages
    When the package manager finishes
    Then Dokku serves my pages again

  Scenario: A server without Dokku is left alone
    Given a server that kept my pages and has no Dokku
    When the package manager finishes
    Then no error pages folder appears

  Scenario Outline: An unknown subdomain's not-found page links to the domain's start page
    When the setup serves the not-found page for unknown subdomains
    Then the not-found page of <domain>'s unknown subdomains links to https://www.<domain>/

    Examples:
      | domain                  |
      | retrospeedlab.com       |
      | datenwissenschaften.com |

  Scenario Outline: Every error page shows a robot at work that fits the error
    When a visitor gets the <code> page
    Then the page shows a robot arm <scene>

    Examples:
      | code | scene                                    |
      | 400  | puzzling over a request it cannot read   |
      | 404  | searching for a missing page             |
      | 500  | servicing a server rack                  |
      | 502  | servicing a server rack                  |
