import socket
import os
import threading
import urllib.parse

# ===== Configuration =====
STUDENT_ID = "1221904"
PORT = int(STUDENT_ID[-3:]) + 5000
HOST = 'localhost'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_DIR = os.path.join(BASE_DIR, 'html')
CSS_DIR = os.path.join(BASE_DIR, 'css')
IMGS_DIR = os.path.join(BASE_DIR, 'imgs')
FILES_DIR = os.path.join(BASE_DIR, 'files')

# تأكد من وجود المجلدات
os.makedirs(FILES_DIR, exist_ok=True)
os.makedirs(HTML_DIR, exist_ok=True)
os.makedirs(CSS_DIR, exist_ok=True)
os.makedirs(IMGS_DIR, exist_ok=True)


# ===== Helper Functions =====
def get_content_type(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    types = {
        '.html': 'text/html; charset=utf-8',
        '.css': 'text/css',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.txt': 'text/plain; charset=utf-8',
        '.pdf': 'application/pdf'
    }
    return types.get(ext, 'application/octet-stream')


def read_file(file_path):
    try:
        with open(file_path, 'rb') as f:
            return f.read()
    except FileNotFoundError:
        return None


def send_response(client_socket, status, content, content_type="text/html"):
    headers = f"HTTP/1.1 {status}\r\nContent-Type: {content_type}\r\n\r\n".encode()
    client_socket.sendall(headers + content)


def handle_client(client_socket, client_address):
    try:
        request_data = client_socket.recv(2048).decode('utf-8')
        if not request_data:
            return

        request_line = request_data.split('\r\n')[0]
        parts = request_line.split()

        if len(parts) < 2:
            return

        method, path = parts[0], parts[1]

        # parse query string
        parsed_url = urllib.parse.urlparse(path)
        route = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        # Logs
        print(f"Client: {client_address[0]}:{client_address[1]} | Resource: {path}", end=" ")

        # Default routes
        if route in ['/', '/index.html', '/main_en.html', '/en']:
            route = '/main_en.html'
        elif route in ['/ar', '/main_ar.html']:
            route = '/main_ar.html'

        # File Request handler - الإصلاح الرئيسي هنا
        if route in ['/T028_1221904_en.html', '/T028_1221904_ar.html']:
            if "file" in query and query["file"]:
                filename = query["file"][0]
                file_path = os.path.join(FILES_DIR, filename)

                print(f"DEBUG: Requested file: {filename}, Path: {file_path}")

                if not os.path.exists(file_path):
                    # 404
                    lang = "ar" if route.endswith("_ar.html") else "en"
                    error_file = os.path.join(HTML_DIR, f'404_{lang}.html')
                    content = read_file(error_file) or b"<h1>404 Not Found</h1>"
                    content = content.replace(b'{{CLIENT_IP}}', f"{client_address[0]}:{client_address[1]}".encode())
                    send_response(client_socket, "404 Not Found", content)
                    print("| Status: 404")
                    return

                elif "private" in filename.lower():
                    # 403
                    lang = "ar" if route.endswith("_ar.html") else "en"
                    error_file = os.path.join(HTML_DIR, f'403_{lang}.html')
                    content = read_file(error_file) or b"<h1>403 Forbidden</h1>"
                    send_response(client_socket, "403 Forbidden", content)
                    print("| Status: 403")
                    return
                else:
                    # 200 - الملف موجود
                    content = read_file(file_path)
                    if content:
                        content_type = get_content_type(file_path)
                        send_response(client_socket, "200 OK", content, content_type)
                        print("| Status: 200")
                        return
            else:
                # إذا لم يكن هناك معلمة file، عرض صفحة النموذج العادية
                file_path = os.path.join(HTML_DIR, route[1:])
                content = read_file(file_path)
                if content:
                    send_response(client_socket, "200 OK", content, get_content_type(file_path))
                    print("| Status: 200")
                    return
                else:
                    send_response(client_socket, "404 Not Found", b"<h1>404 Not Found</h1>")
                    print("| Status: 404")
                    return

        # Handle css/img/html requests العادية
        if route.startswith('/css/'):
            file_path = os.path.join(CSS_DIR, route[5:])
        elif route.startswith('/imgs/'):
            file_path = os.path.join(IMGS_DIR, route[6:])
        else:
            file_path = os.path.join(HTML_DIR, route[1:])

        if not os.path.exists(file_path):
            lang = 'ar' if route.endswith('_ar.html') else 'en'
            error_file = os.path.join(HTML_DIR, f'404_{lang}.html')
            content = read_file(error_file) or b"<h1>404 Not Found</h1>"
            content = content.replace(b'{{CLIENT_IP}}', f"{client_address[0]}:{client_address[1]}".encode())
            send_response(client_socket, "404 Not Found", content)
            print("| Status: 404")
        elif "private" in os.path.basename(file_path).lower():
            lang = 'ar' if route.endswith('_ar.html') else 'en'
            error_file = os.path.join(HTML_DIR, f'403_{lang}.html')
            content = read_file(error_file) or b"<h1>403 Forbidden</h1>"
            send_response(client_socket, "403 Forbidden", content)
            print("| Status: 403")
        else:
            content = read_file(file_path)
            if content:
                send_response(client_socket, "200 OK", content, get_content_type(file_path))
                print("| Status: 200")
            else:
                send_response(client_socket, "500 Internal Server Error", b"<h1>500 Error</h1>")
                print("| Status: 500")

    except Exception as e:
        print(f"| Error: {e}")
        try:
            send_response(client_socket, "500 Internal Server Error", b"<h1>500 Server Error</h1>")
        except:
            pass
    finally:
        client_socket.close()
        print("-" * 60)


def start_server():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server_socket.bind((HOST, PORT))
        server_socket.listen(5)
        print(f"Server started on http://{HOST}:{PORT}")
        print("=" * 60)
        print("Available files in /files directory:")
        for file in os.listdir(FILES_DIR):
            print(f"  - {file}")
        print("=" * 60)

        while True:
            client_socket, client_address = server_socket.accept()
            threading.Thread(target=handle_client, args=(client_socket, client_address), daemon=True).start()

    except KeyboardInterrupt:
        print("\nServer shutting down...")
    finally:
        server_socket.close()


if __name__ == "__main__":
    start_server()