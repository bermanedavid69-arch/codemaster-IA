import json
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

API_URL = "http://127.0.0.1:8000"
ROOT = __import__("pathlib").Path(__file__).resolve().parent


class CodeMasterDesktop:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("CodeMaster AI")
        self.root.geometry("900x650")
        self.root.minsize(620, 460)
        self.conversation_id = str(uuid4())
        self.events: queue.Queue = queue.Queue()
        self.server_process = None
        self.busy = False
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        threading.Thread(target=self._ensure_server, daemon=True).start()
        self.root.after(100, self._poll_events)

    def _build_ui(self) -> None:
        self.root.configure(bg="#101827")
        header = tk.Frame(self.root, bg="#172338", padx=16, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="CodeMaster AI", bg="#172338", fg="white",
                 font=("Segoe UI", 16, "bold")).pack(side="left")
        self.status = tk.StringVar(value="Connexion au moteur…")
        tk.Label(header, textvariable=self.status, bg="#172338", fg="#9fb3c8",
                 font=("Segoe UI", 9)).pack(side="right")

        controls = tk.Frame(self.root, bg="#101827", padx=14, pady=8)
        controls.pack(fill="x")
        tk.Label(controls, text="Moteur :", bg="#101827", fg="white").pack(side="left")
        self.mode = tk.StringVar(value="auto")
        ttk.Combobox(controls, textvariable=self.mode, values=("auto", "local", "cloud"),
                     state="readonly", width=10).pack(side="left", padx=8)
        tk.Button(controls, text="Nouvelle conversation", command=self.new_conversation,
                  bg="#26364d", fg="white", relief="flat", padx=10).pack(side="right")

        self.chat = tk.Text(self.root, wrap="word", state="disabled", bg="#172338",
                            fg="#e8eef7", insertbackground="white", relief="flat",
                            padx=16, pady=14, font=("Segoe UI", 11))
        self.chat.pack(fill="both", expand=True, padx=14, pady=(4, 10))
        self.chat.tag_configure("user", foreground="#8fc7ff", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("assistant", foreground="#9ee6b0", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("body", foreground="#e8eef7", spacing3=10)
        self.chat.tag_configure("error", foreground="#ff9b9b")

        bottom = tk.Frame(self.root, bg="#101827", padx=14, pady=12)
        bottom.pack(fill="x")
        self.entry = tk.Text(bottom, height=3, wrap="word", bg="#26364d", fg="white",
                             insertbackground="white", relief="flat", padx=10, pady=8,
                             font=("Segoe UI", 10))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self._enter_to_send)
        self.send_button = tk.Button(bottom, text="Envoyer", command=self.send,
                                     bg="#2878d0", fg="white", relief="flat",
                                     padx=18, pady=12)
        self.send_button.pack(side="left", padx=(10, 0))
        self.entry.focus_set()

    def _append(self, author: str, content: str, tag: str) -> None:
        self.chat.configure(state="normal")
        self.chat.insert("end", author + "\n", tag)
        self.chat.insert("end", content.strip() + "\n\n", "body")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _health(self) -> bool:
        try:
            with urlopen(API_URL + "/health", timeout=2) as response:
                return response.status == 200
        except (URLError, TimeoutError, OSError):
            return False

    def _ensure_server(self) -> None:
        if not self._health():
            try:
                self.server_process = subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "main:app",
                     "--host", "127.0.0.1", "--port", "8000"],
                    cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                )
            except OSError as exc:
                self.events.put(("fatal", f"Impossible de démarrer le moteur : {exc}"))
                return
        for _ in range(40):
            if self._health():
                self.events.put(("status", "Moteur connecté"))
                return
            time.sleep(0.5)
        self.events.put(("fatal", "Le moteur ne répond pas sur 127.0.0.1:8000."))

    def _enter_to_send(self, event):
        if not event.state & 0x0001:
            self.send()
            return "break"
        return None

    def send(self) -> None:
        message = self.entry.get("1.0", "end").strip()
        if not message or self.busy:
            return
        self.entry.delete("1.0", "end")
        self._append("Vous", message, "user")
        self.busy = True
        self.send_button.configure(state="disabled", text="…")
        self.status.set("CodeMaster réfléchit…")
        threading.Thread(target=self._request_reply, args=(message, self.mode.get()), daemon=True).start()

    def _request_reply(self, message: str, mode: str) -> None:
        payload = json.dumps({
            "message": message,
            "conversation_id": self.conversation_id,
            "mode": mode
        }).encode("utf-8")
        request = Request(API_URL + "/chat", data=payload,
                          headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request, timeout=240) as response:
                data = json.loads(response.read().decode("utf-8"))
            self.events.put(("reply", data))
        except HTTPError as exc:
            try:
                detail = json.loads(exc.read().decode("utf-8")).get("detail", str(exc))
            except (ValueError, OSError):
                detail = str(exc)
            self.events.put(("error", str(detail)))
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            self.events.put(("error", f"Connexion au moteur impossible : {exc}"))

    def _poll_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "status":
                    self.status.set(value)
                elif kind == "fatal":
                    self.status.set("Moteur indisponible")
                    messagebox.showerror("CodeMaster AI", value)
                elif kind == "reply":
                    self.conversation_id = value["conversation_id"]
                    self._append(f"CodeMaster ({value.get('mode', '?')} / {value.get('model', '?')})",
                                 value["reply"], "assistant")
                    self.status.set("Prêt")
                    self.busy = False
                    self.send_button.configure(state="normal", text="Envoyer")
                elif kind == "error":
                    self._append("Erreur", value, "error")
                    self.status.set("Erreur du modèle")
                    self.busy = False
                    self.send_button.configure(state="normal", text="Envoyer")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def new_conversation(self) -> None:
        self.conversation_id = str(uuid4())
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self._append("CodeMaster", "Nouvelle conversation. Je t'écoute.", "assistant")

    def close(self) -> None:
        if self.server_process and self.server_process.poll() is None:
            self.server_process.terminate()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = CodeMasterDesktop(window)
    window.mainloop()
