# TCP Chat Application

A multithreaded, command-line chat application built with Python and TCP sockets. The server manages concurrent client connections and supports public and private messaging through a custom text-based protocol.

Originally developed for CS 4390 (Computer Networks) at The University of Texas at Dallas.

## Features

- Concurrent client connections using Python threads
- Broadcast and private messaging
- Unique username registration and validation
- User join and departure notifications
- Graceful disconnection with server acknowledgment
- Protocol-specific error handling
- Thread synchronization using locks to protect shared resources

## Technologies

Python 3, TCP/IP, socket programming, multithreading, and Python's `unittest` framework (optional test suite).

## Project Structure

```text
server.py              # Client connections, registration, and message routing
client.py              # Interactive command-line chat client
README.md              # Project documentation
```

The test-enabled version also includes `tests/test_chat.py`, `TESTING.md`, and `test-results.txt`.

## Getting Started

### Requirements

- Python 3
- A terminal (or VS Code's integrated terminal)

No third-party packages or university server access are required.

Download or clone the repository and open a terminal in the directory containing `server.py` and `client.py`.

### 1. Start the server

```bash
python3 server.py
```

The server listens on port `12345`. By default it binds to `0.0.0.0` (all IPv4 interfaces). For local-only testing, change `HOST` in `server.py` to `127.0.0.1` before starting it.

### 2. Start a client

Open a second terminal in the same directory:

```bash
python3 client.py
```

When prompted, enter:

```text
Enter server hostname: 127.0.0.1
Enter server port: 12345
Enter username: Alice
```

### 3. Connect additional users

Open another terminal, run `python3 client.py`, and use the same hostname and port with a different username, such as `Bob`.

## Chat Commands

| Action | Example |
| --- | --- |
| Broadcast a message | `Hello everyone!` |
| Send a private message | `/private Bob Hello Bob!` |
| Leave the chat | `quit` |

To stop the server, press `Ctrl+C` in the server terminal.

## Testing and Performance

A baseline automated integration test run on a local Linux environment using Python 3.13 produced the following results:

| Metric | Result |
| --- | ---: |
| Simultaneously registered TCP clients | 110 |
| Verified broadcast deliveries | 109/109 |
| Verified private message deliveries | 110/110 |
| Total verified chat message deliveries | 219 |
| Automated tests passed | 8/9 |

The tests cover registration, messaging, error handling, disconnects, TCP stream framing, and concurrent connections. The load test used simulated clients on localhost; it does not establish maximum server capacity or internet-scale performance.

If using the test-enabled version, stop any running server on port `12345`, then run:

```bash
python3 -m unittest discover -s tests -v
```

The baseline includes one failing UTF-8 regression test. See `TESTING.md` and `test-results.txt` in the test-enabled version for details.

## Known Limitations

- A multibyte UTF-8 character split across TCP receives can cause a decoding error and disconnect a client.
- The application is intended for educational use on trusted networks; messages are not encrypted by the application.

## Future Improvements

- Buffer incoming bytes before decoding to handle fragmented UTF-8 characters.
- Add automated testing through GitHub Actions.
- Measure message delivery latency and sustained throughput.

## Author

Estrella Avila — Computer Science student at UT Dallas.