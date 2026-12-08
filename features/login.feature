@US-01
Feature: Login and logout
  As Lena (test engineer)
  I want to log in with my account
  So that only authorised people can see and change fleet data

  @REQ-008
  Scenario: Successful login
    Given I am on the login page
    When I log in as "tester" with password "battery123"
    Then I see the fleet dashboard
    And the dashboard shows "tester" as the current user

  @REQ-008
  Scenario Outline: Wrong credentials are rejected
    Given I am on the login page
    When I log in as "<username>" with password "<password>"
    Then I see the error "Invalid username or password"
    And I stay on the login page

    Examples:
      | username | password       |
      | tester   | wrong-password |
      | nobody   | battery123     |
      |          |                |

  @REQ-008
  Scenario: Dashboard is protected
    Given I am not logged in
    When I open the dashboard directly
    Then I am redirected to the login page

  @REQ-008
  Scenario: Logout ends the session
    Given I am logged in as "tester"
    When I log out
    And I open the dashboard directly
    Then I am redirected to the login page

  @REQ-004
  Scenario: API login returns a token
    When I call POST /api/login with valid credentials
    Then the response status is 200
    And the response contains a token and the role "editor"
