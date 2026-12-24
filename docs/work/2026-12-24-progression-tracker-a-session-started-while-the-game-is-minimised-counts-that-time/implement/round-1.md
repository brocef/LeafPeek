# Implement, round 1

As the spec says. The four new tests failed before (length 600 in place of 0).

**One older test changed:** `test_a_session_that_goes_on_while_the_game_is_away_has_its_rates_too` clicked Resume in a state with a new picture while its made-up game was minimised. The stand-in now gives states without a picture, and without visible values, while it is away.
