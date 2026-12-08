@US-06
Feature: Role-based access
  As Markus (viewer)
  I want read-only access
  So that I cannot change lab data by mistake

  @REQ-005
  Scenario: Viewer sees a read-only detail page
    Given I am logged in as "viewer"
    When I open the detail page of BAT-002
    Then I see the hint "You have read-only access."
    And there is no measurement form

  @REQ-005
  Scenario: Viewer cannot record a measurement through the API
    Given I have a valid viewer token
    When I post a measurement for BAT-001
    Then the response status is 403
    And the data of BAT-001 is unchanged
