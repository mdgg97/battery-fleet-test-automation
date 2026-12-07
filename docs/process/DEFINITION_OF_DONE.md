# Definition of Ready and Definition of Done

## Definition of Ready – a story can enter the sprint when
- [ ] It is written as *As a … I want … so that …*
- [ ] It has acceptance criteria (Gherkin where possible)
- [ ] It is linked to a requirement (REQ-xxx) or a new requirement is added
- [ ] It is estimated in story points
- [ ] Dependencies and test data are known

## Definition of Done – a story is done when
- [ ] Code and tests are merged into `main` through a pull request
- [ ] All CI checks are green (lint, unit, API, UI, coverage threshold)
- [ ] New tests are marked with `@pytest.mark.req(...)` and appear in the traceability matrix
- [ ] Acceptance criteria are verified and checked off in the issue
- [ ] No open critical or major defects for this story
- [ ] Documentation (README / docs) is updated if behaviour changed
- [ ] The issue is closed and the board shows it in *Done*
