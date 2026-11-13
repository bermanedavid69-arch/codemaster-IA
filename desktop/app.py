from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT / "engine"
BASE_URL = "http://127.0.0.1:8000"
POLL_MS = 8000


class EngineClient:
    def request(self, path: str, payload: dict | None = None, timeout: int = 180) -> dict:
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(
            BASE_URL + path,
            data=data,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="GET" if payload is None else "PUT" if path.endswith("/settings") else "POST",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Erreur HTTP {exc.code}: {detail[:800]}") from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise RuntimeError(
                "Le moteur local ne répond pas. Démarre-le avec le bouton « Démarrer le moteur » "
                "et vérifie qu'Ollama fonctionne. " + str(exc)
            ) from exc


class CodeMasterWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CodeMaster AI — Assistant local")
        self.geometry("1080x740")
        self.minsize(820, 600)
        self.configure(bg="#111827")

        self.client = EngineClient()
        self.tasks: queue.Queue = queue.Queue()
        self.conversation_id: str | None = None
        self.engine_process: subprocess.Popen | None = None
        self.busy = False

        self._configure_style()
        self._build_header()
        self._build_tabs()
        self._build_footer()
        self.after(150, self._drain_tasks)
        self.after(500, self.refresh_health)
        self.after(POLL_MS, self._periodic_health)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _configure_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#111827")
        style.configure("Panel.TFrame", background="#1f2937")
        style.configure("TLabel", background="#111827", foreground="#e5e7eb", font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background="#1f2937", foreground="#e5e7eb")
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 18), foreground="#f9fafb")
        style.configure("Muted.TLabel", foreground="#9ca3af")
        style.configure("TButton", font=("Segoe UI", 10), padding=(10, 7))
        style.configure("Accent.TButton", background="#2563eb", foreground="white")
        style.map("Accent.TButton", background=[("active", "#1d4ed8")])
        style.configure("TNotebook", background="#111827", borderwidth=0)
        style.configure("TNotebook.Tab", background="#374151", foreground="#e5e7eb", padding=(16, 9))
        style.map("TNotebook.Tab", background=[("selected", "#2563eb")], foreground=[("selected", "white")])
        style.configure("Treeview", background="#1f2937", fieldbackground="#1f2937", foreground="#e5e7eb")
        style.configure("TEntry", fieldbackground="#1f2937", foreground="#f9fafb")
        style.configure("TSpinbox", fieldbackground="#1f2937", foreground="#f9fafb")

    def _build_header(self):
        header = ttk.Frame(self, padding=(18, 14))
        header.pack(fill="x")
        ttk.Label(header, text="CodeMaster AI", style="Title.TLabel").pack(side="left")
        self.health_var = tk.StringVar(value="Vérification du moteur…")
        ttk.Label(header, textvariable=self.health_var, style="Muted.TLabel").pack(side="left", padx=18)
        self.start_button = ttk.Button(header, text="Démarrer le moteur", command=self.start_engine)
        self.start_button.pack(side="right")

    def _build_tabs(self):
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.chat_tab = ttk.Frame(self.tabs, padding=14)
        self.cyber_tab = ttk.Frame(self.tabs, padding=14)
        self.learning_tab = ttk.Frame(self.tabs, padding=14)
        self.gpu_tab = ttk.Frame(self.tabs, padding=14)
        self.diag_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.chat_tab, text="Conversation")
        self.tabs.add(self.cyber_tab, text="Expertise cyber")
        self.tabs.add(self.learning_tab, text="Apprentissage")
        self.tabs.add(self.gpu_tab, text="Entraînement GPU")
        self.tabs.add(self.diag_tab, text="Diagnostic Windows")
        self._build_chat()
        self._build_cyber()
        self._build_learning()
        self._build_gpu()
        self._build_diagnostics()

    def _build_chat(self):
        self.chat_tab.columnconfigure(0, weight=1)
        self.chat_tab.rowconfigure(0, weight=1)
        self.chat_view = tk.Text(
            self.chat_tab, wrap="word", state="disabled", bg="#0b1220", fg="#e5e7eb",
            insertbackground="white", relief="flat", padx=14, pady=12,
            font=("Segoe UI", 10), spacing3=7,
        )
        self.chat_view.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.chat_view.tag_configure("user", foreground="#93c5fd", font=("Segoe UI Semibold", 10))
        self.chat_view.tag_configure("assistant", foreground="#86efac", font=("Segoe UI Semibold", 10))
        self.chat_view.tag_configure("error", foreground="#fca5a5")
        self.chat_input = tk.Text(
            self.chat_tab, height=4, wrap="word", bg="#1f2937", fg="#f9fafb",
            insertbackground="white", relief="flat", padx=10, pady=9, font=("Segoe UI", 10),
        )
        self.chat_input.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        self.chat_input.bind("<Control-Return>", self._send_shortcut)
        self.send_button = ttk.Button(self.chat_tab, text="Envoyer", style="Accent.TButton", command=self.send_message)
        self.send_button.grid(row=1, column=1, padx=(10, 0), pady=(12, 0), sticky="ns")
        ttk.Label(self.chat_tab, text="Ctrl + Entrée pour envoyer · Conversation conservée pendant cette session", style="Muted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w", pady=(7, 0))

    def _build_cyber(self):
        ttk.Label(self.cyber_tab, text="Moteur d'expertise en cybersécurité", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.cyber_tab, text="Recherche dans les cas techniques intégrés au moteur.", style="Muted.TLabel").pack(anchor="w", pady=(4, 12))
        line = ttk.Frame(self.cyber_tab)
        line.pack(fill="x")
        self.cyber_query = ttk.Entry(line)
        self.cyber_query.pack(side="left", fill="x", expand=True)
        self.cyber_query.bind("<Return>", lambda _event: self.search_cyber())
        ttk.Button(line, text="Rechercher", command=self.search_cyber).pack(side="left", padx=(8, 0))
        self.cyber_result = self._output_box(self.cyber_tab)
        self.cyber_result.pack(fill="both", expand=True, pady=(12, 0))
        ttk.Button(self.cyber_tab, text="Actualiser le profil", command=self.load_cyber_profile).pack(anchor="e", pady=(8, 0))

    def _build_learning(self):
        ttk.Label(self.learning_tab, text="Apprentissage autonome à la demande", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            self.learning_tab,
            text="CodeMaster recherche des sources, construit un cours et conserve les résultats dans sa mémoire locale. Aucun réentraînement n'est lancé.",
            style="Muted.TLabel", wraplength=850,
        ).pack(anchor="w", pady=(4, 12))
        line = ttk.Frame(self.learning_tab)
        line.pack(fill="x")
        self.learning_topic = ttk.Entry(line)
        self.learning_topic.pack(side="left", fill="x", expand=True)
        self.learning_topic.insert(0, "Cryptographie moderne")
        self.learning_depth = tk.StringVar(value="expert")
        ttk.Combobox(
            line, textvariable=self.learning_depth, state="readonly", width=16,
            values=("introductory", "intermediate", "advanced", "expert"),
        ).pack(side="left", padx=8)
        ttk.Button(line, text="Étudier ce sujet", style="Accent.TButton",
                   command=self.start_learning).pack(side="left")
        controls = ttk.Frame(self.learning_tab)
        controls.pack(fill="x", pady=(8, 0))
        ttk.Button(controls, text="Actualiser les apprentissages",
                   command=self.refresh_learning).pack(side="left")
        answer_line = ttk.Frame(self.learning_tab)
        answer_line.pack(fill="x", pady=(10, 0))
        ttk.Label(answer_line, text="Réponses au test (indices 0 à 3, séparés par des virgules) :").pack(side="left")
        self.learning_answers = ttk.Entry(answer_line)
        self.learning_answers.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(answer_line, text="Valider le test", command=self.submit_learning_attempt).pack(side="left")
        self.learning_result = self._output_box(self.learning_tab)
        self.learning_result.pack(fill="both", expand=True, pady=(12, 0))

    def start_learning(self):
        topic = self.learning_topic.get().strip()
        if not topic:
            messagebox.showwarning("Sujet manquant", "Saisis le sujet que CodeMaster doit étudier.")
            return
        payload = {"topic": topic, "depth": self.learning_depth.get()}
        def done(result, error):
            if error:
                self._set_output(self.learning_result, error)
                return
            self.current_study_id = result.get("id")
            self._set_output(self.learning_result, result)
            self.after(2500, self.refresh_current_study)
        self._run_async("Démarrage de l'étude…",
                        lambda: self.client.request("/learning/study", payload, timeout=15), done)

    def refresh_current_study(self):
        study_id = getattr(self, "current_study_id", None)
        if not study_id or self.busy:
            return
        def done(result, error):
            if error:
                self._set_output(self.learning_result, error)
                return
            self._set_output(self.learning_result, result)
            if result.get("status") in {"queued", "researching", "synthesizing", "generating_course", "generating_assessment"}:
                self.after(3500, self.refresh_current_study)
        path = "/learning/studies/" + study_id
        self._run_async("Suivi de l'apprentissage…",
                        lambda: self.client.request(path, timeout=15), done)

    def submit_learning_attempt(self):
        study_id = getattr(self, "current_study_id", None)
        if not study_id:
            messagebox.showwarning("Aucune étude", "Lance ou sélectionne d'abord une étude.")
            return
        try:
            answers = [int(value.strip()) for value in self.learning_answers.get().split(",") if value.strip()]
        except ValueError:
            messagebox.showerror("Réponses invalides", "Utilise des indices numériques séparés par des virgules.")
            return
        if not answers:
            messagebox.showwarning("Réponses manquantes", "Saisis les indices de tes réponses.")
            return
        def done(result, error):
            if error:
                self._set_output(self.learning_result, error)
                return
            self._set_output(self.learning_result, result)
            self.learning_answers.delete(0, "end")
            self.refresh_current_study()
        self._run_async("Correction de l'évaluation…",
                        lambda: self.client.request("/learning/studies/" + study_id + "/attempt",
                                                    {"answers": answers}, timeout=30), done)

    def refresh_learning(self):
        def done(result, error):
            if error:
                self._set_output(self.learning_result, error)
                return
            self._set_output(self.learning_result, result)
        self._run_async("Chargement des apprentissages…",
                        lambda: self.client.request("/learning/studies", timeout=15), done)

    def _build_gpu(self):
        ttk.Label(self.gpu_tab, text="Préparation de l'entraînement distant", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.gpu_tab, text="Objectif configuré : jusqu'à 3 heures par jour, sans dépense autorisée.", style="Muted.TLabel").pack(anchor="w", pady=(4, 12))
        controls = ttk.Frame(self.gpu_tab)
        controls.pack(fill="x")
        ttk.Label(controls, text="Heures cibles par jour :").pack(side="left")
        self.gpu_hours = tk.IntVar(value=3)
        ttk.Spinbox(controls, from_=1, to=3, width=5, textvariable=self.gpu_hours).pack(side="left", padx=8)
        ttk.Button(controls, text="Enregistrer", command=self.save_gpu_settings).pack(side="left")
        ttk.Button(controls, text="Actualiser l'état", command=self.load_gpu_status).pack(side="left", padx=8)
        self.gpu_result = self._output_box(self.gpu_tab)
        self.gpu_result.pack(fill="both", expand=True, pady=(12, 0))

    def _build_diagnostics(self):
        ttk.Label(self.diag_tab, text="Diagnostic local Windows", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            self.diag_tab,
            text="Lecture seule : système, processeur, espace disque et disponibilité d'Ollama. Aucun scan réseau.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 12))
        ttk.Button(self.diag_tab, text="Lancer le diagnostic", command=self.load_diagnostics).pack(anchor="w")
        self.diag_result = self._output_box(self.diag_tab)
        self.diag_result.pack(fill="both", expand=True, pady=(12, 0))

    def _build_footer(self):
        footer = ttk.Frame(self, padding=(16, 0, 16, 12))
        footer.pack(fill="x")
        ttk.Label(footer, text="Fonctionne en local · Windows 10/11 · Interface Tkinter sans dépendance graphique externe", style="Muted.TLabel").pack(side="left")
        ttk.Button(footer, text="Vérifier la connexion", command=self.refresh_health).pack(side="right")

    def _output_box(self, parent):
        box = tk.Text(parent, wrap="word", state="disabled", bg="#0b1220", fg="#e5e7eb",
                      insertbackground="white", relief="flat", padx=12, pady=10, font=("Consolas", 9))
        return box

    def _set_output(self, widget, value):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2))
        widget.configure(state="disabled")

    def _append_chat(self, label, content, tag):
        self.chat_view.configure(state="normal")
        self.chat_view.insert("end", label + "\n", tag)
        self.chat_view.insert("end", content.strip() + "\n\n")
        self.chat_view.configure(state="disabled")
        self.chat_view.see("end")

    def _run_async(self, label, operation, callback):
        if self.busy:
            return
        self.busy = True
        self.health_var.set(label)
        def worker():
            try:
                result = operation()
                self.tasks.put((callback, result, None))
            except Exception as exc:
                self.tasks.put((callback, None, str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _drain_tasks(self):
        try:
            while True:
                callback, result, error = self.tasks.get_nowait()
                self.busy = False
                callback(result, error)
        except queue.Empty:
            pass
        self.after(150, self._drain_tasks)

    def _simple_callback(self, result, error):
        self.health_var.set("Erreur : " + error if error else "Moteur local connecté")

    def _periodic_health(self):
        self.refresh_health()
        self.after(POLL_MS, self._periodic_health)

    def refresh_health(self):
        def done(result, error):
            self.busy = False
            if error:
                self.health_var.set("Moteur déconnecté")
            else:
                provider = result.get("provider", {})
                model = provider.get("model") or "modèle non configuré"
                self.health_var.set(f"Moteur prêt · {model}" if provider.get("available") else f"API active · {provider.get('detail', model)}")
        if not self.busy:
            self._run_async("Vérification…", lambda: self.client.request("/health", timeout=4), done)

    def start_engine(self):
        if self.engine_process and self.engine_process.poll() is None:
            messagebox.showinfo("CodeMaster AI", "Le moteur démarré par cette fenêtre fonctionne déjà.")
            return
        try:
            health = self.client.request("/health", timeout=3)
            messagebox.showinfo("CodeMaster AI", "Le moteur répond déjà. Aucun second serveur n'a été lancé.")
            self.health_var.set("Moteur déjà actif")
            return
        except Exception:
            pass
        if not (ENGINE_DIR / "main.py").is_file():
            messagebox.showerror("Erreur", f"Fichier moteur introuvable : {ENGINE_DIR / 'main.py'}")
            return
        env = os.environ.copy()
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            self.engine_process = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
                cwd=str(ENGINE_DIR), env=env, creationflags=creation_flags,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            self.health_var.set("Démarrage du moteur…")
            self.after(1800, self.refresh_health)
        except OSError as exc:
            messagebox.showerror("Démarrage impossible", str(exc))

    def send_message(self):
        message = self.chat_input.get("1.0", "end").strip()
        if not message or self.busy:
            return
        self.chat_input.delete("1.0", "end")
        self._append_chat("Vous", message, "user")
        payload = {"message": message, "conversation_id": self.conversation_id}
        def done(result, error):
            self.busy = False
            if error:
                self._append_chat("CodeMaster", error, "error")
                self.health_var.set("Échec de la requête")
                return
            self.conversation_id = result.get("conversation_id")
            self._append_chat("CodeMaster", result.get("reply", "Réponse vide."), "assistant")
            self.health_var.set("Conversation active · " + result.get("mode", "local"))
        self._run_async("CodeMaster réfléchit…", lambda: self.client.request("/chat", payload, timeout=240), done)

    def _send_shortcut(self, _event):
        self.send_message()
        return "break"

    def search_cyber(self):
        query = self.cyber_query.get().strip()
        if not query:
            return
        path = "/cybersecurity/expertise/search?query=" + __import__("urllib.parse", fromlist=["quote"]).quote(query) + "&limit=5"
        self._run_async("Recherche expertise…", lambda: self.client.request(path, timeout=120),
                        lambda result, error: self._set_output(self.cyber_result, error or result))

    def load_cyber_profile(self):
        self._run_async("Chargement du profil cyber…", lambda: self.client.request("/cybersecurity/expertise"),
                        lambda result, error: self._set_output(self.cyber_result, error or result))

    def load_gpu_status(self):
        def done(result, error):
            if error:
                self._set_output(self.gpu_result, error)
                return
            self.gpu_hours.set(int(result.get("settings", {}).get("daily_target_hours", 3)))
            self._set_output(self.gpu_result, result)
        self._run_async("Vérification GPU…", lambda: self.client.request("/training/gpu/status"), done)

    def save_gpu_settings(self):
        hours = max(1, min(3, int(self.gpu_hours.get())))
        payload = {
            "daily_target_hours": hours,
            "provider_readiness_checks": True,
            "automatic_launch": False,
            "automatic_paid_fallback": False,
            "providers": ["kaggle", "google_colab"],
        }
        self._run_async("Enregistrement paramètres GPU…",
                        lambda: self.client.request("/training/gpu/settings", payload, timeout=10),
                        lambda result, error: self._set_output(self.gpu_result, error or result))

    def load_diagnostics(self):
        self._run_async("Diagnostic local…", lambda: self.client.request("/diagnostics/local", timeout=10),
                        lambda result, error: self._set_output(self.diag_result, error or result))

    def _on_close(self):
        if self.engine_process and self.engine_process.poll() is None:
            try:
                self.engine_process.terminate()
            except OSError:
                pass
        self.destroy()


if __name__ == "__main__":
    CodeMasterWindow().mainloop()
