import socket
import threading

# server - specify host name and and port number
HOST = input("Enter server hostname: ")
PORT = int(input("Enter server port: "))

# track when the client requests to exit and receives server confirmation
waiting_for_exit = threading.Event()
exit_ack_received = threading.Event()


# receive and process incoming server messages in a separate thread
def receive_messages(client_socket, initial_buffer=b""):
    buffer = initial_buffer.decode("utf-8")

    try:
        while True:
            # process complete messages already in the buffer
            while "\n" in buffer:
                message, buffer = buffer.split("\n", 1)

                # server error messages
                if message == "ERR 3":
                    print("\nError: Private message recipient does not exist.")

                elif message == "ERR 4":
                    print("\nError: Invalid or unexpected message.")

                elif message.startswith("MSG "):
                    parts = message.split(" ", 2)

                    if len(parts) == 3:
                        sender = parts[1]
                        text = parts[2]
                        print(f"\n{sender}: {text}")

                else:
                    print(f"\nServer: {message}")

                # EXIT is acknowledgement
                if message.startswith("ACK "):
                    if waiting_for_exit.is_set():
                        exit_ack_received.set()

            data = client_socket.recv(1024)

            if not data:
                print("\nServer disconnected.")
                break

            # decode received data and add it to the buffer
            buffer += data.decode("utf-8")

    except (OSError, UnicodeDecodeError):
        print("\nConnection closed.")


# create the TCP client socket
client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# connect to the server
client_socket.connect((HOST, PORT))

print("Successfully connected to the server!")


# store incoming data until a complete server response is received
buffer = b""

while True:
    username = input("Enter username: ")

    # send the registration request
    request = f"REG {username}\n"
    client_socket.sendall(request.encode("utf-8"))

    # keep receiving until a complete response arrives
    while b"\n" not in buffer:
        data = client_socket.recv(1024)

        if not data:
            raise ConnectionError("Server disconnected.")

        buffer += data

    # extract one complete response
    response_bytes, buffer = buffer.split(b"\n", 1)
    response = response_bytes.decode("utf-8")

    # chatroom information display
    if response.startswith("ACK "):
        parts = response.split()

        user_count = int(parts[1])
        users = parts[2:]

        print("Registration successful!")
        print("Number of users:", user_count)
        print("Users:", ", ".join(users))
        break
    # display error 0 if username is already taken
    elif response == "ERR 0":
        print("Username is already taken. Please try again.")
    # display error 1 if username is too long
    elif response == "ERR 1":
        print("Username is too long. Please try again.")
    # display error 2 if username contains spaces
    elif response == "ERR 2":
        print("Username cannot contain spaces. Please try again.")
    # resgistration failure
    else:
        print("Registration failed:", response)
        client_socket.close()
        raise SystemExit(1)


# run a separate thread to receive messages while the user types
receiver_thread = threading.Thread(
    target=receive_messages,
    args=(client_socket, buffer),
    daemon=True
)

receiver_thread.start()


# constantly accept user input for sending messages or exiting the chat
try:
    while True:
        message = input("Enter message (or quit): ")

        # exiting the chat
        if message.lower() == "quit":
            waiting_for_exit.set()

            client_socket.sendall(b"EXIT\n")

            print("Waiting for server acknowledgment...")

            if exit_ack_received.wait(timeout=5):
                print("Exit acknowledged by server.")
            else:
                print("Timed out waiting for EXIT acknowledgment.")

            break

        # private messages
        if message.startswith("/private "):
            parts = message.split(" ", 2)

            if len(parts) != 3 or not parts[1] or not parts[2]:
                print("Usage: /private username message")
                continue

            recipient = parts[1]
            private_text = parts[2]

            request = f"PMSG {recipient} {private_text}\n"

        # broadcast messages
        else:
            request = f"MESG {message}\n"

        client_socket.sendall(request.encode("utf-8"))

except (KeyboardInterrupt, EOFError):
    print("\nLeaving chat.")

finally:
    client_socket.close()
