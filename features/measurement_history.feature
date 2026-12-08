@US-08 @sprint-1 @QA-4
Feature: Measurement history (new in Sprint 1 – tests are written first)
  As Markus (fleet manager)
  I want to see the measurement history of a battery
  So that I can see how fast it degrades

  @REQ-011
  Scenario: History lists measurements newest first
    Given I am logged in as "tester"
    And I record measurements of 2.8 Ah and then 2.6 Ah for BAT-001
    When I open the detail page of BAT-001
    Then the history shows 3 entries
    And the first entry is 2.6 Ah with SoH 86.7 %
    And the last entry is the initial value 2.85 Ah

  @REQ-011
  Scenario: Rejected measurements are not stored in the history
    Given I am logged in as "tester"
    When I record a measurement of 0 Ah for BAT-001
    Then the history of BAT-001 still shows 1 entry

  @REQ-011
  Scenario: History is available through the API
    Given I have a valid API token
    When I call GET /api/batteries/BAT-001/measurements
    Then the response status is 200
    And every entry has a measured capacity, a SoH and a timestamp
