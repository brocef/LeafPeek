# Implement, round 1

- The test failed first: the browser still held its end of the pipe 20 seconds after its starter was killed. With the job it passes in under a second.
- The job closes with the `Popen` object, so a browser cannot outlive the test's own hold on it either.
- `measure_browser_picture.py` starts its browser through Node and not through `start`; it is run by hand and is not changed.
