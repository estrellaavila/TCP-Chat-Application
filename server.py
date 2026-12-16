import socket
import threading

# store registered usernames and their sockets
users = {}

# prevent multiple threads from modifying user data at the same time
users_lock = threading.Lock()

# prevent multiple threads from sending to the same socket simultaneously
send_locks = {}


# username validation
def validate_username(username):
    if len(username) < 1:
        return 4

    if len(username) > 32:
        return 1

    if any(char.isspace() for char in username):
        return 2

    if username in users:
        return 0

    return None


# send a message to a client
def send_message(client_socket, message):
    with users_lock:
        send_lock = send_locks.get(client_socket)

    if send_lock is None:
        return False

    try:
        with send_lock:
            client_socket.sendall(message.encode("utf-8"))
        return True

    except OSError:
        return False


# display a message to all users except the sender
def broadcast_message(sender, message):
    response = f"MSG {sender} {message}\n"

    with users_lock:
        recipients = [
            client_socket
            for username, client_socket in users.items()
            if username != sender
        ]

    for client_socket in recipients:
        if not send_message(client_socket, response):
            print("Failed to deliver broadcast message.")


# send a private message to a specific user
def private_message(sender, recipient, message):
    with users_lock:
        recipient_socket = users.get(recipient)

    if recipient_socket is None:
        return False

    response = f"MSG {sender} {message}\n"
    return send_message(recipient_socket, response)


# notification for when users joins or leaves
def notify_users(message, exclude=None):
    with users_lock:
        recipients = [
            client_socket
            for username, client_socket in users.items()
            if username != exclude
        ]

    for client_socket in recipients:
        if not send_message(client_socket, message + "\n"):
            print("Failed to send notification.")


# communication with a connected client
def handle_client(client_socket, client_address):
    print(f"Client connected from {client_address}")

    buffer = ""
    username = None

    try:
        while True:
            data = client_socket.recv(1024)

            if not data:
                break

            buffer += data.decode("utf-8")

            # process complete messages
            while "\n" in buffer:
                message, buffer = buffer.split("\n", 1)

                print(f"Complete message: {message}")

                newly_registered = False

                # username registration
                if message.startswith("REG "):
                    requested_username = message[4:]

                    with users_lock:
                        if username is not None:
                            response = "ERR 4\n"

                        else:
                            error = validate_username(requested_username)

                            if error is not None:
                                response = f"ERR {error}\n"

                            else:
                                users[requested_username] = client_socket
                                username = requested_username
                                newly_registered = True

                                user_list = " ".join(users.keys())
                                response = f"ACK {len(users)} {user_list}\n"

                    send_message(client_socket, response)

                    if newly_registered:
                        notify_users(
                            f"MSG SERVER {username} has joined the chat",
                            exclude=username
                        )

                # broadcast messages
                elif message.startswith("MESG "):
                    if username is None:
                        send_message(client_socket, "ERR 4\n")

                    else:
                        broadcast_text = message[5:]
                        broadcast_message(username, broadcast_text)

                # private messages
                elif message.startswith("PMSG "):
                    if username is None:
                        send_message(client_socket, "ERR 4\n")

                    else:
                        parts = message.split(" ", 2)

                        if len(parts) != 3 or not parts[1] or not parts[2]:
                            send_message(client_socket, "ERR 4\n")

                        else:
                            recipient = parts[1]
                            private_text = parts[2]

                            success = private_message(
                                username,
                                recipient,
                                private_text
                            )

                            if not success:
                                send_message(client_socket, "ERR 3\n")

                # client exit
                elif message == "EXIT":
                    if username is None:
                        send_message(client_socket, "ERR 4\n")

                    else:
                        with users_lock:
                            if users.get(username) is client_socket:
                                del users[username]

                            remaining_users = " ".join(users.keys())
                            count = len(users)

                        response = f"ACK {count}"

                        if remaining_users:
                            response += f" {remaining_users}"

                        response += "\n"

                        send_message(client_socket, response)

                        notify_users(
                            f"MSG SERVER {username} has left the chat"
                        )

                        username = None
                        return

                # invalid commands
                else:
                    send_message(client_socket, "ERR 4\n")

    except (OSError, UnicodeDecodeError) as error:
        print(f"Client error: {error}")

    finally:
        disconnected_username = None

        with users_lock:
            if username is not None:
                if users.get(username) is client_socket:
                    del users[username]
                    disconnected_username = username

            send_locks.pop(client_socket, None)

        if disconnected_username is not None:
            notify_users(
                f"MSG SERVER {disconnected_username} has left the chat"
            )

        client_socket.close()
        print(f"Client disconnected: {client_address}")


# server configuration
HOST = "0.0.0.0"
PORT = 12345

# create the TCP server socket
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

server_socket.bind((HOST, PORT))
server_socket.listen()

print(f"Server listening on port {PORT}")
print("Waiting for clients to connect...")


# accept the incoming client connections
try:
    while True:
        client_socket, client_address = server_socket.accept()

        with users_lock:
            send_locks[client_socket] = threading.Lock()

        # daemon threads utilized so they do not keep the server running
        # after the main server is shut down
        client_thread = threading.Thread(
            target=handle_client,
            args=(client_socket, client_address),
            daemon=True
        )

        client_thread.start()

# server shutting down notification when ctrl+c is pressed
except KeyboardInterrupt:
    print("\nServer shutting down.")

finally:
    server_socket.close()
