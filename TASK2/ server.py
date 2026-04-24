import socket
import threading
import random
import time

# --- إعدادات اللعبة الأولية ---
# يمكنك تغيير student_id لأغراض الاختبار
STUDENT_ID = "1221904"  # مثال: استخدم معرف طالب حقيقي من فريقك

TCP_PORT = int(STUDENT_ID[-3:]) + 3000
UDP_PORT = int(STUDENT_ID[:3]) + 6000

MIN_PLAYERS = 2
MAX_PLAYERS = 4
TIME_PER_QUESTION = 10  # ثواني
NUMBER_OF_QUESTIONS = 5

# قائمة بالأسئلة والإجابات (يمكنك إضافة المزيد)
QUESTIONS = [
    {
        "question": "Q1: What does HTTP stand for?\na) Hyper Transfer Text Protocol\nb) HyperText Transfer Protocol\nc) High Text Transmission Protocol\nd) None of the above",
        "answer": "b"},
    {
        "question": "Q2: Which layer is responsible for routing data between networks?\na) Application Layer\nb) Transport Layer\nc) Network Layer\nd) Data Link Layer",
        "answer": "c"},
    {"question": "Q3: What is the default port for HTTP?\na) 21\nb) 23\nc) 80\nd) 443", "answer": "c"},
    {
        "question": "Q4: Which protocol provides reliable, ordered, and error-checked delivery of a stream of octets?\na) UDP\nb) ICMP\nc) TCP\nd) ARP",
        "answer": "c"},
    {
        "question": "Q5: What does DNS stand for?\na) Domain Name System\nb) Data Network Service\nc) Digital Naming Structure\nd) Dynamic Network Server",
        "answer": "a"}
]

# هياكل بيانات لتخزين حالة اللعبة
players_tcp_connections = {}  # {username: tcp_socket}
players_scores = {}  # {username: score}
players_udp_addresses = {}  # {username: (ip, port)}
registered_players_count = 0
game_started = False
current_question_index = -1
question_start_time = 0

# قفل لتزامن الوصول إلى المتغيرات المشتركة
lock = threading.Lock()


def broadcast_tcp(message):
    """يرسل رسالة عبر TCP لجميع اللاعبين المسجلين."""
    for username, conn_socket in players_tcp_connections.items():
        try:
            conn_socket.sendall(message.encode('utf-8'))
        except socket.error as e:
            print(f"Error sending to {username}: {e}")


def handle_player_registration(conn, addr):
    """يتعامل مع تسجيل اللاعبين عبر TCP."""
    global registered_players_count, game_started

    while True:
        try:
            data = conn.recv(1024).decode('utf-8').strip()
            if not data:
                break

            if data.startswith("JOIN "):
                requested_username = data[5:]

                with lock:
                    if game_started:
                        conn.send("Game already started. Cannot join now.".encode('utf-8'))
                        break
                    if requested_username in players_tcp_connections:
                        conn.send("Username already taken. Choose another.".encode('utf-8'))
                    elif registered_players_count >= MAX_PLAYERS:
                        conn.send("Maximum players reached. Cannot join.".encode('utf-8'))
                    else:
                        players_tcp_connections[requested_username] = conn
                        players_scores[requested_username] = 0
                        registered_players_count += 1
                        print(
                            f"Player {requested_username} joined from {addr}. Total players: {registered_players_count}")
                        conn.send(f"Welcome, {requested_username}! Waiting for other players...".encode('utf-8'))
                        broadcast_tcp(
                            f"Player {requested_username} has joined. {registered_players_count}/{MAX_PLAYERS} players.")

                        if registered_players_count >= MIN_PLAYERS and not game_started:
                            game_started = True
                            print("Minimum players reached. Starting game in a moment...")
                            broadcast_tcp("Minimum players reached. Game will start shortly!")
                            # بدء جولات المسابقة في Thread منفصل
                            threading.Thread(target=game_loop).start()
                        break
            else:
                conn.send("Invalid command. Use 'JOIN <username>'.".encode('utf-8'))

        except socket.error as e:
            print(f"Error handling TCP connection for {addr}: {e}")
            with lock:
                # إزالة اللاعب إذا انقطع الاتصال
                for username, player_conn in list(players_tcp_connections.items()):
                    if player_conn == conn:
                        del players_tcp_connections[username]
                        del players_scores[username]
                        if username in players_udp_addresses:
                            del players_udp_addresses[username]
                        registered_players_count -= 1
                        print(f"Player {username} disconnected. Remaining players: {registered_players_count}")
                        broadcast_tcp(f"Player {username} has left the game.")
                        break
            break
    # لا نغلق الاتصال هنا لأننا قد نحتاجه لاحقًا للنتائج النهائية


def udp_listener():
    """يستمع لإجابات اللاعبين عبر UDP."""
    global players_udp_addresses

    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.bind(('', UDP_PORT))
    print(f"UDP listener started on port {UDP_PORT}")

    while True:
        try:
            data, addr = udp_sock.recvfrom(1024)
            message = data.decode('utf-8').strip()

            if not game_started or current_question_index == -1:
                udp_sock.sendto("Game not active or no question yet.".encode('utf-8'), addr)
                continue

            # تنسيق الرسالة المتوقع: "ANSWER <username> <answer_choice>"
            parts = message.split(' ', 2)
            if len(parts) == 3 and parts[0] == "ANSWER":
                username = parts[1]
                player_answer = parts[2].lower()

                with lock:
                    if username not in players_tcp_connections:
                        udp_sock.sendto("You are not registered in the game.".encode('utf-8'), addr)
                        continue

                    # حفظ عنوان UDP للاعب إذا لم يكن معروفًا بعد
                    if username not in players_udp_addresses:
                        players_udp_addresses[username] = addr
                        print(f"Received UDP from {username} at {addr}")

                    # التحقق من أن اللاعب لم يجب على السؤال الحالي بعد
                    # (يمكن إضافة آلية لمنع الإجابات المتعددة للسؤال نفسه)

                    correct_answer = QUESTIONS[current_question_index]["answer"]
                    feedback = ""
                    if player_answer == correct_answer:
                        players_scores[username] += 1
                        feedback = "Correct!"
                    else:
                        feedback = "Wrong!"

                    udp_sock.sendto(feedback.encode('utf-8'), addr)
                    print(
                        f"Player {username} answered '{player_answer}'. Feedback: {feedback}. Score: {players_scores[username]}")
            elif message.startswith("REGISTER_UDP "):
                # هذا جزء اختياري لتسجيل عنوان UDP بوضوح
                # يمكن أن يرسل العميل رسالة JOIN_UDP <username> عند بدء اللعبة
                username = message[13:]
                with lock:
                    if username in players_tcp_connections and username not in players_udp_addresses:
                        players_udp_addresses[username] = addr
                        print(f"Player {username} registered UDP address: {addr}")
                        udp_sock.sendto("UDP address registered.".encode('utf-8'), addr)
                    else:
                        udp_sock.sendto("Registration failed or already registered.".encode('utf-8'), addr)
            else:
                udp_sock.sendto("Invalid UDP command.".encode('utf-8'), addr)

        except socket.error as e:
            print(f"UDP socket error: {e}")
        except Exception as e:
            print(f"Error in UDP listener: {e}")


def game_loop():
    """تدير جولات المسابقة."""
    global current_question_index, question_start_time, game_started

    time.sleep(2)  # إعطاء اللاعبين بعض الوقت للاستعداد

    for q_index in range(NUMBER_OF_QUESTIONS):
        with lock:
            if not game_started or registered_players_count < MIN_PLAYERS:
                print("Game stopped due to insufficient players or game_started flag.")
                break  # توقف اللعبة إذا لم يعد هناك عدد كافٍ من اللاعبين

            current_question_index = q_index
            question_data = QUESTIONS[current_question_index]
            question_text = f"--- Question {q_index + 1}/{NUMBER_OF_QUESTIONS} ---\n{question_data['question']}\nYou have {TIME_PER_QUESTION} seconds to answer."

            print(f"Broadcasting question {q_index + 1}")
            broadcast_tcp(question_text)
            question_start_time = time.time()

        # الانتظار لمدة السؤال
        time.sleep(TIME_PER_QUESTION)

        # يمكننا هنا معالجة اللاعبين الذين لم يجيبوا أو إرسال الإجابة الصحيحة
        with lock:
            print(
                f"Time's up for question {q_index + 1}. Correct answer was: {QUESTIONS[current_question_index]['answer']}")
            broadcast_tcp(
                f"Time's up! Correct answer: {QUESTIONS[current_question_index]['answer']}\nYour current score: {players_scores}")

        time.sleep(2)  # فاصل بين الأسئلة

    # نهاية اللعبة: إعلان النتائج
    announce_results()

    # إعادة تعيين حالة اللعبة للسماح بلعبة جديدة إذا لزم الأمر
    with lock:
        game_started = False
        current_question_index = -1
        # يجب مسح قائمة اللاعبين والنتائج إذا أردنا بدء لعبة جديدة تمامًا
        # أو يمكن الإبقاء عليها إذا كان النظام يسمح بإعادة الجولة بنفس اللاعبين
        print("Game finished. Waiting for new players or next game.")


def announce_results():
    """يعلن النتائج النهائية والفائز عبر TCP."""
    final_results = "--- Final Results ---\n"
    winner = None
    highest_score = -1

    with lock:
        # فرز النتائج تنازليًا
        sorted_scores = sorted(players_scores.items(), key=lambda item: item[1], reverse=True)

        for username, score in sorted_scores:
            final_results += f"{username}: {score} points\n"
            if score > highest_score:
                highest_score = score
                winner = username
            elif score == highest_score and winner:  # في حالة التعادل
                winner += f" and {username}"  # يمكن تحسين هذا لإظهار قائمة كاملة بالمتعادلين

        if winner:
            final_results += f"\nWinner(s): {winner} with {highest_score} points!"
        else:
            final_results += "No winner (no players or no scores)."

    print(final_results)
    broadcast_tcp(final_results)


def main():
    """الوظيفة الرئيسية لتشغيل الخادم."""
    print(f"Server starting with TCP Port: {TCP_PORT}, UDP Port: {UDP_PORT}")

    # بدء مستمع UDP في Thread منفصل
    udp_thread = threading.Thread(target=udp_listener)
    udp_thread.daemon = True  # سيتم إنهاء الـ thread هذا عند إنهاء البرنامج الرئيسي
    udp_thread.start()

    # إعداد TCP socket لاستقبال الاتصالات الجديدة
    tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # لإعادة استخدام المنفذ بسرعة
    tcp_sock.bind(('', TCP_PORT))
    tcp_sock.listen(5)
    print(f"TCP server listening on port {TCP_PORT}")

    while True:
        try:
            conn, addr = tcp_sock.accept()
            print(f"New TCP connection from {addr}")
            # التعامل مع كل اتصال لاعب في thread منفصل لتسجيله
            player_handler_thread = threading.Thread(target=handle_player_registration, args=(conn, addr))
            player_handler_thread.daemon = True
            player_handler_thread.start()
        except KeyboardInterrupt:
            print("Server shutting down.")
            break
        except Exception as e:
            print(f"Error accepting TCP connection: {e}")

    tcp_sock.close()
    print("Server gracefully shut down.")


if __name__ == "__main__":
    main()