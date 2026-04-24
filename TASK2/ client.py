import socket
import threading
import sys
import time

# --- إعدادات العميل الأولية ---
SERVER_IP = "127.0.0.1"  # يجب أن يكون IP الخادم هنا، 127.0.0.1 للاختبار المحلي
# قم بتغيير STUDENT_ID ليتوافق مع ID المستخدم في الخادم لاحتساب المنافذ
STUDENT_ID_FOR_PORTS = "1221904"

TCP_SERVER_PORT = int(STUDENT_ID_FOR_PORTS[-3:]) + 3000
UDP_SERVER_PORT = int(STUDENT_ID_FOR_PORTS[:3]) + 6000

username = ""
tcp_socket = None
udp_socket = None
game_active = False


def listen_tcp(sock):
    """يستمع لرسائل TCP من الخادم (الأسئلة والنتائج النهائية)."""
    global game_active
    while True:
        try:
            data = sock.recv(4096).decode('utf-8')
            if not data:
                print("Server closed TCP connection.")
                game_active = False
                break

            print(f"\n--- TCP Message ---\n{data}\n")

            if "Game will start shortly!" in data:
                game_active = True
                # يمكن هنا إرسال رسالة لتسجيل عنوان UDP للعميل إذا لزم الأمر
                send_udp_message(f"REGISTER_UDP {username}")
            elif "Final Results" in data:
                game_active = False  # اللعبة انتهت
                print("Game has ended. Press Enter to exit.")
                break  # يمكن أن يكون من الأفضل عدم كسر الحلقة فورًا لضمان قراءة جميع الرسائل

        except socket.error as e:
            print(f"TCP socket error: {e}")
            game_active = False
            break
        except Exception as e:
            print(f"Error in TCP listener: {e}")
            game_active = False
            break


def send_udp_message(message):
    """يرسل رسالة عبر UDP إلى الخادم."""
    try:
        udp_socket.sendto(message.encode('utf-8'), (SERVER_IP, UDP_SERVER_PORT))
    except socket.error as e:
        print(f"UDP send error: {e}")


def listen_udp_feedback():
    """يستمع لردود فعل UDP من الخادم."""
    try:
        # ربط socket UDP بمنفذ محلي عشوائي
        udp_socket.bind(('', 0))
        print(f"UDP client bound to local port: {udp_socket.getsockname()[1]}")
    except socket.error as e:
        print(f"UDP bind error: {e}")
        return

    while True:
        try:
            data, server_addr = udp_socket.recvfrom(1024)
            feedback = data.decode('utf-8')
            print(f"\n--- UDP Feedback ---\n{feedback}\n")
        except socket.error as e:
            print(f"UDP listen error: {e}")
            break
        except Exception as e:
            print(f"Error in UDP feedback listener: {e}")


def main():
    global username, tcp_socket, udp_socket

    username = input("Enter your username: ")
    if not username:
        print("Username cannot be empty. Exiting.")
        return

    # --- إعداد TCP socket ---
    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        tcp_socket.connect((SERVER_IP, TCP_SERVER_PORT))
        print(f"Connected to TCP server at {SERVER_IP}:{TCP_SERVER_PORT}")
    except socket.error as e:
        print(f"Could not connect to TCP server: {e}")
        return

    # --- إعداد UDP socket ---
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # ربط socket UDP بمنفذ محلي عشوائي
    try:
        udp_socket.bind(('', 0))
        print(f"UDP client started on port {udp_socket.getsockname()[1]}")
    except socket.error as e:
        print(f"UDP bind error: {e}")
        udp_socket.close()
        tcp_socket.close()
        return

    # بدء thread للاستماع لرسائل TCP
    tcp_listen_thread = threading.Thread(target=listen_tcp, args=(tcp_socket,))
    tcp_listen_thread.daemon = True
    tcp_listen_thread.start()

    # إرسال طلب الانضمام (JOIN)
    try:
        tcp_socket.sendall(f"JOIN {username}".encode('utf-8'))
    except socket.error as e:
        print(f"Error sending JOIN request: {e}")
        tcp_socket.close()
        udp_socket.close()
        return

    # بدء thread للاستماع لردود فعل UDP (مثل "Correct!"/"Wrong!")
    udp_feedback_thread = threading.Thread(target=listen_udp_feedback)
    udp_feedback_thread.daemon = True
    udp_feedback_thread.start()

    # إرسال رسالة لتسجيل عنوان UDP للخادم
    send_udp_message(f"REGISTER_UDP {username}")

    print("Waiting for game to start... You can type your answers when questions appear.")
    print("Type 'ANSWER <your_choice>' (e.g., 'ANSWER b') when a question is active.")

    try:
        while True:
            # قراءة الإدخال من المستخدم للإجابات
            user_input = input("")  # تسمح للمستخدم بالكتابة بحرية

            if user_input.lower() == 'exit':
                print("Exiting game.")
                break

            if game_active and user_input.upper().startswith("ANSWER "):
                # إرسال الإجابة عبر UDP
                answer_choice = user_input[7:].strip().lower()  # استخلاص الحرف
                if len(answer_choice) == 1 and answer_choice in ['a', 'b', 'c', 'd']:
                    send_udp_message(f"ANSWER {username} {answer_choice}")
                else:
                    print("Invalid answer format. Use 'ANSWER a', 'ANSWER b', etc.")
            elif not game_active:
                print("Game is not active or has not started yet. Please wait.")
            else:
                print("Unknown command. Please wait for questions or type 'ANSWER <choice>'.")

    except KeyboardInterrupt:
        print("Client shutting down.")
    finally:
        if tcp_socket:
            tcp_socket.close()
        if udp_socket:
            udp_socket.close()
        print("Client gracefully shut down.")


if __name__ == "__main__":
    main()