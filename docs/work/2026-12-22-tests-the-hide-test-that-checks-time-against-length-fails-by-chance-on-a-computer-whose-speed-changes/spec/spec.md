# Spec

Both timing tests of `tests/test_hide.py` time the short text right before and right after the long one, up to three times, and compare within each group.

1. A computer that becomes half as fast during the test fails nothing.
2. A time that grows with the square of the length still fails, also when the speed changes.
