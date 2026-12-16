# Integration and concurrency testing

## Reproduce

Run `python3 -m unittest discover -s tests -v` from the project root. Python standard library only. Stop any existing service on port 12345 first. Run on a trusted local machine: the original server binds to all interfaces, although the test clients connect only to localhost.

## Baseline results

Nine automated tests ran in 8.552 seconds in a Linux sandbox (Python 3.13): eight passed, one failed. See `test-results.txt` for the raw output. A separate smoke test ran the original interactive client using scripted hostname, port, username, and quit input; registration and exit acknowledgement succeeded.

| Test | Result |
| --- | --- |
| 110 concurrent registered clients | Pass |
| Username validation and registration | Pass |
| Broadcast and join notification | Pass |
| Private routing and errors | Pass |
| Unregistered commands | Pass |
| Exit and username reuse | Pass |
| Abrupt disconnect | Pass |
| ASCII stream fragmentation and coalescing | Pass |
| UTF-8 character split across receives | Fail (timeout waiting for delivery) |

The load case holds 110 sockets open, verifies 109 deliveries of a broadcast and 110 private deliveries in a ring, then checks the exit acknowledgement and remaining user list. It uses simulated clients on loopback, not human users or a distributed network. It does not measure maximum capacity, sustained throughput, latency, or performance under slow clients.

## Known defect

`server.py` decodes each received chunk using `data.decode("utf-8")`. TCP is a byte stream and may split a multibyte UTF-8 character between reads. In the regression test, the bytes for the final character in `café` are sent separately; the server closes the sending connection and the intended recipient times out. The client receive loop has a similar per-chunk decoding pattern (not directly tested here). A future fix is to buffer bytes until a newline before decoding complete messages, or use an incremental UTF-8 decoder, then rerun tests. The original application is preserved unchanged.

## Resume wording

Validated support for 110 concurrent TCP client connections through automated Python integration testing, verifying 219 broadcast and private message deliveries.

Do not claim all tests passed or that 110 is the maximum capacity.
