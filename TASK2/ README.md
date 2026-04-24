Quiz Game Client-Server (Task 2)

This project implements a multiplayer quiz game using a hybrid TCP/UDP client-server model, as specified in Task 2 of the ENCS3320 - Computer Networks project.

Objective

The objective is to develop a robust quiz game where the server manages player registration, question broadcasting, scoring, and result announcement. TCP is used for reliable communication (registration, questions, final results), while UDP is employed for fast-paced answer submission during quiz rounds.

Architecture

The game follows a client-server architecture:

Server (server.py):

Listens for TCP connections for player registration.

Manages game state, including registered players, scores, and current question.

Broadcasts quiz questions to players via TCP.

Receives player answers via UDP.

Provides instant feedback to players via UDP.

Announces final scores and winners via TCP.

Client (client.py):

Connects to the server via TCP for registration and receiving game updates.

Sends answers to the server via UDP.

Listens for TCP messages (questions, results) and UDP feedback (correct/wrong).

Port Numbers

The server uses custom port numbers derived from a specified STUDENT_ID (which should be one of the team members' IDs).

TCP Port: last 3 digits of STUDENT_ID + 3000

UDP Port: first 3 digits of STUDENT_ID + 6000

Example: If STUDENT_ID = 1221904

TCP Port: 904 + 3000 = 3904

UDP Port: 122 + 6000 = 6122

Note: Ensure the STUDENT_ID_FOR_PORTS in client.py matches the STUDENT_ID used in server.py.

Game Features

Multiplayer Mode: Supports 2 to 4 players.

Player Registration (TCP): Clients register with unique usernames.

Hybrid Gameplay:

Server sends quiz questions via TCP.

Players submit answers quickly via UDP.

Scoring: +1 point for correct answers, 0 for wrong/no answer.

Winner Announcement (TCP): After all rounds, the server announces final scores and the winner(s).

Initial Settings:

Time per question: 10 seconds

Number of questions: 5

Allowed libraries: socket, threading, random, time

How to Run
Prerequisites

Python 3.x installed.

Server Setup

Open server.py:

Modify the STUDENT_ID variable to reflect one of your team members' IDs. This will set the TCP and UDP port numbers.

(Optional) You can customize the QUESTIONS list.

Run the Server:

code
Bash
download
content_copy
expand_less

python server.py

The server will start listening on the calculated TCP and UDP ports.

Client Setup

Open client.py:

Modify the SERVER_IP variable to the IP address of the machine running the server. Use 127.0.0.1 for local testing.

Ensure STUDENT_ID_FOR_PORTS matches the STUDENT_ID set in server.py to correctly calculate the server's port numbers.

Run the Client: Open a new terminal for each client you want to connect (minimum 2, maximum 4).

code
Bash
download
content_copy
expand_less
IGNORE_WHEN_COPYING_START
IGNORE_WHEN_COPYING_END
python client.py

Enter Username: When prompted, enter a unique username for each client.

Gameplay

Join: Clients will connect via TCP and send a JOIN <username> request.

Wait for Players: The server will inform clients about new players joining. The game will start automatically once the minimum number of players (2) has joined.

Questions: The server will broadcast questions via TCP.

Answer: When a question appears, clients should submit their answer using the format ANSWER <choice> (e.g., ANSWER b). Answers are sent via UDP.

Feedback: The server will send immediate feedback ("Correct!" or "Wrong!") via UDP.

Results: After all questions, the server will announce the final scores and the winner(s) via TCP.

Code Structure

server.py:

broadcast_tcp(message): Sends a message to all connected clients via TCP.

handle_player_registration(conn, addr): Manages new TCP connections for player registration.

udp_listener(): Dedicated thread for listening to UDP messages (player answers and UDP registration).

game_loop(): Orchestrates the quiz rounds, broadcasting questions, waiting for answers, and tracking time.

announce_results(): Calculates and broadcasts final scores and the winner.

main(): Initializes TCP and UDP sockets, starts listener threads, and accepts new client connections.

client.py:

listen_tcp(sock): Dedicated thread for receiving TCP messages from the server (questions, game start/end notifications, final results).

send_udp_message(message): Sends UDP messages to the server (answers, UDP registration).

listen_udp_feedback(): Dedicated thread for receiving UDP feedback from the server (correct/wrong answer).

main(): Connects to the server via TCP, sets up UDP, registers the player, and handles user input for answering questions.

Known Issues / Limitations

Duplicate Answers: The current implementation does not prevent a player from sending multiple answers to the same question within the time limit. Only the first valid answer might be registered, or it might override previous ones depending on the precise timing and server processing.

Player Disconnection Mid-Game: While basic disconnection handling is in place, abrupt client disconnections during a game round might not be handled perfectly, potentially leading to errors or an imbalanced game.

Error Handling: Robust error handling for all edge cases (e.g., malformed messages, network drops) could be further improved.

User Interface: The client has a command-line interface. No graphical user interface is provided.

Future Enhancements (beyond project scope)

Prevent Duplicate Answers: Implement a mechanism to only accept the first answer for a given question from each player.

Robust Disconnection Handling: Gracefully handle disconnections, perhaps by marking players as inactive or removing them from the game if they disconnect.

Persistent Scores: Store scores in a file or database.

More Game Modes: Add variations like timed rounds, different question types, etc.

Leaderboard: Display a global leaderboard.

GUI: Develop a graphical user interface for a better user experience.

Security: Implement basic security measures like input validation to prevent malicious inputs.

Feel free to contact the team if you have any questions.